# NXOperator

`NXOperator` is a small Python library that drives **Siemens NX / Designcenter through its user interface**: it finds windows, captures the screen, reads labels with OCR, and sends real mouse and keyboard input.

It deliberately does **not** import an NX SDK and has no NXOpen / journal / batch path. Everything it does can be watched on screen, which makes it useful for reproducible UI walkthroughs, screenshots for documentation, and conservative desktop automation where a CAD API is not allowed.

Tested against **Designcenter / NX 2606** on Windows 11 (1832×1026 desktop).

![Final model built through the NX UI](docs/steps/10-final-model.png)

## What it gives you

- **Window layer** — enumerate visible windows, focus a target, resolve dialogs by title, report rectangles and process names.
- **Quick start** — `quick_start(name)` launches Designcenter/NX when it is not already running, waits for the start page, opens File → New, selects the Model template, types the part name, confirms and returns the `Designcenter Modeling` window. `launch_designcenter()` is available separately when only the launch/wait step is needed.
- **Pointer** — move, click, double-click, right-click, drag (with intermediate waypoints) and wheel scroll.
- **Viewport mouse objects** — `op.mouse` is a `ViewportMouse` exposing the NX 2606 viewport mouse map as callable objects: `select`, `add_select`, `toggle_select`, `box_select`, `edit`, `context_menu`, `rotate` (MB2 drag), `pan` (Shift+MB2), `zoom_drag` (Ctrl+MB2), `zoom` (wheel), `pan_chord` (MB2+MB3), `zoom_chord` (MB1+MB2), sketch entity drag, PMI label drag and Drafting pan. `op.mouse.actions` / `actions_for("Sketch")` return the discovered `MouseAction` objects (chord, NX effect, modules, evidence). The drag / scroll primitives now take `modifiers`, and `op.chord_drag` holds several mouse buttons at once. See [`docs/nx-mouse-manual.md`](docs/nx-mouse-manual.md).
- **Keyboard** — chords (`ctrl+s`, `alt+f4`), named keys, repeatable keys and Unicode text. Virtual-key events include the scan code; several apps (NX included) ignore VK-only synthetic input.
- **Screen** — GDI screen capture to PNG with no Pillow dependency.
- **OCR locator** — `find` text on screen and click its line box. The default `ocr_engine="auto"` prefers **RapidOCR** (Python + ONNX Runtime), which returns per-region boxes, text and confidence through its JSON result. If RapidOCR is not installed, NXOperator falls back to the OCR that ships with Windows through PowerShell + WinRT. `ocr_engine="rapid"` forces RapidOCR; `ocr_engine="windows"` forces the fallback. The constructor sets the default and `op.ocr(..., ocr_engine="windows")` can override it for one call (used by the Show and Hide wrapper when RapidOCR drops a highlighted tree row). Coordinates are mapped back to screen pixels; RapidOCR lines carry an optional `score`.
- **Quick actions** — `switch_app("Modeling")` / `switch_app("Assemblies")` switches the NX application, `click_action("PMI", "Linear")` opens a recorded ribbon command, and `list_actions()` returns the catalogue. The catalogue in `nxoperator/actions.py` records the tab/button coordinates and the application shortcuts observed in NX 2606 screenshots; unrecorded commands fall back to OCR.
- **Shortcut book** — `op.shortcuts` is a callable object containing the recorded NX shortcuts. `op.shortcuts.list()` queries them, `op.shortcuts("Modeling")` sends `Ctrl+M`, and explicit chords such as `op.shortcuts("ctrl+space")` also work.
- **Interface capture** — `capture_interface(path, title=..., region=...)` saves a PNG of a named interface (for example the NX `Linear Dimension` dialog or an embedded ribbon region). It uses the same Win32 GDI screen-capture path as `screenshot`; `region` is relative to the captured window.
- **Command search results** — `op.search("Dimension")` opens NX's real Ctrl+Space search and returns the visible `SearchResult` rows (name, category, screen box, confidence); `op.click_search_result("Linear Dimension")` selects one. NX's search popup is owner-drawn, so the Win32 popup window is located through window enumeration and its rows are read with OCR.
- **NX helpers** — `invoke_search_command("Cylinder")` uses the real Ctrl+Space command search, clears stale search text and picks a result from the search popup. `set_wcs_point(x, y, z)` switches an NX **Point** dialog to Cursor Location by OCR-selecting that row from the method popup (a fixed second row hits *Inferred Point* and the typed coordinates are silently ignored), fills WCS XC/YC/ZC and confirms it.
- **PMI helpers** — `nxoperator.pmi` wraps the NX 2606 PMI application switch, command search, arc-center pick and exit-without-saving; `nxoperator.centermark` wraps the **PMI Center Mark** command as objects (`op.open_center_mark()` → `CenterMarkDialog`: Location Select Object / position / `Create Multiple Center Marks`, Orientation, Associated Objects, Settings — Gap / Center Cross / Extension, Set Extension Individually, Display as Center Point, Angle Value / Associative, Style Width and the Object Color palette — footer and title-bar gear menu) while keeping the original function helpers. See [`docs/nx-center-mark.md`](docs/nx-center-mark.md). `nxoperator.boltcircle` wraps the validated **PMI Bolt Circle Centerline** UI sequence (open command, Type `Through 3 or More Points` / `Center Point`, `Full Circle`, select circular edges, `< OK >`) and also exposes the dialog as objects: `op.open_bolt_circle()` → `BoltCircleDialog` with `placement` (Type / Show Shortcuts / Select Object (N) / Full Circle), `orientation`, `associated`, `inherit`, `settings` (`legend`, `dimensions` — Gap / Center Cross / Extension / Set Extension Individually — and `style` — Width / Color palette), `footer` (OK / Apply / Cancel) and `dialog_options` (Reset / Help / Close). The helpers find the dialog by title so they work when NX docks it at the left or right edge. See [`docs/nx-bolt-circle.md`](docs/nx-bolt-circle.md). `nxoperator.centerline` wraps the validated **PMI Centerline** command both as function helpers (open, face pick, reset, `< OK >`) and as objects: `op.open_centerline()` → `CenterlineDialog` with `face`, `associated`, `settings.legend` / `dimensions` / `style`, `footer` and `dialog_options` (gear menu including Save Favorite As..., Collapse Dialog, Reset and Help). See [`docs/nx-centerline.md`](docs/nx-centerline.md).
- **Show and Hide dialog objects** — `op.open_show_and_hide()` returns a `ShowHideDialog` for the NX 2606 **View → Content → Show and Hide** dialog. Its `rows` / `names` expose the object-type tree (`All` / `Geometry` / `Bodies` / `Solid Bodies` / `Sketches` / `Datums` / `Coordinate Systems` / `PMI Objects` / `PMI Dimensions`), `show(name)` / `hide(name)` click a row's real Show/Hide icon, `show_all()` / `hide_all()` use the `All` row, `expand(name)` / `collapse(name)` toggle tree nodes, `status()` reads the `N objects hidden` / `N objects shown` message, and `dialog_options.collapse()` / `expand_dialog()` handle the title-bar collapse state. See [`docs/nx-showhide-dialog.md`](docs/nx-showhide-dialog.md).
- **Assign Material dialog objects** — `op.open_assign_material()` returns an `AssignMaterialDialog` for **Tools > Assign Materials**: `bodies` (`Select Body (n)`), `select_body_at`, `select_all_bodies`, `select_bodies_without_material`, `set_material_mode` / `show_shortcuts`, the **Libraries** tree (`libraries`, `set_library`), the **Materials** table (`material_rows`, `select_material`), the material row context menu (`material_context_menu`, `material_action`), `new_material(type)` → `MaterialDialog` (Name / Label / Description, Environment / View, Coatings-Formability-Performance Predictor-Visualization-Pedestrian options, property categories and numeric values such as Mass Density / Young's Modulus / Poisson's Ratio, `OK`/`Cancel`), plus `footer` and `dialog_options`. See [`docs/nx-assign-material-dialog.md`](docs/nx-assign-material-dialog.md).
- **PMI Rapid Dimension dialog objects** - `op.open_rapid_dimension()` returns a `RapidDimensionDialog` for **PMI > Dimension > Rapid**: `references` (`Select First Object` / `Select Second Object` rows with `pick_first` / `pick_second` and tick/required/active state), `origin` (`Specify Location`, `Place Automatically`), `orientation` (`Lock Plane`, `Alternate Plane` / `Project onto Plane`, `Specify Plane`), `associated` (`Select Object (n)`), `measurement` (the nine Methods and `Show Shortcuts`), `settings` (`Rapid Dimension Settings` window and `Select Dimension to Inherit`), `footer` (Close) and `dialog_options` (gear / Reset / Help). See [`docs/nx-rapid-dimension-dialog.md`](docs/nx-rapid-dimension-dialog.md).
- **Offset Region dialog objects** - `op.open_offset_region()` returns an `OffsetRegionDialog` for NX 2606 **Home > Synchronous Modeling > Offset** (Ctrl+Space `Offset Region` fallback): `face` (`Select Face (n)` with the nine-rule HUD, rule menu and `...` Options window), `face_finder` (Results / Settings / Reference tabs, the Found list, Use Face Finder and the seven criteria, the Reference dropdown), `offset` (`Distance`, its clear X and the HUD Distance), `settings` (`Overflow Behavior`), `preview` / `footer` (Preview, Show Result, OK / Apply / Cancel) and `dialog_options` (Dialog Options Less / More, favorites, Collapse Dialog, Reset, Help, Close). Reverse Direction is not exposed on NX 2606. See [`docs/nx-offset-region-dialog.md`](docs/nx-offset-region-dialog.md).
- **Explosions panel and Edit Explosion dialog objects** — `op.open_explosions()` returns the NX 2606 **Assemblies > Explosions** panel: column rows (Name / Used in Views / Work), the eight toolbar actions (New Explosion, Copy to New Explosion, Edit Explosion, Create Traceline, Show/Hide, Delete, Information), the row context menu and inline Rename. New/Copy/Edit open the `EditExplosionDialog` (Select Component (n) + viewport picking, Explosion Type Manual/Automatic, Specify Orientation and Move Handles Only, Auto-explode All/Selected, Unexplode Selected/All, Original Position, Settings > Explosion Name + Auto-explode > Use Additional Directions, OK/Apply/Cancel); Create Traceline opens `TracelinesDialog`; Information is an `ExplosionInformation` listing. See [`docs/nx-explode-dialog.md`](docs/nx-explode-dialog.md).
- **Sketch helpers** — `new_part(name, folder)` creates a Model part; `create_sketch("Top")` enters a sketch on the XY plane; `sketch_rectangle(width, height)` / `sketch_circle(diameter)` draw from typed Width/Height/Diameter fields; `sketch_offset_curves(distance)` runs NX 2606's **Offset Curve** (rubber-band select → Distance → OK); `close_panel()` and `exit_without_saving()` finish the session. See [`docs/nx-sketch-offset.md`](docs/nx-sketch-offset.md) for the full sketch/offset walkthrough and screenshots.
- **Drafting (工程图) objects** — `op.open_new_sheet()` / `op.open_edit_sheet()` / `op.open_sheet_dialog()` return a `SheetDialog` for the NX 2606 Create Drawing (Sheet) dialog: Size mode (Use Template / Standard Size / Custom Size), Size (A4…A0), Scale (20:1…1:100), template list, Height/Length, Sheets in Drawing, Drawing Sheet Name, Sheet Number, Revision and Settings (Units, Projection, Always Start View Creation, View Creation Wizard / Base View Command). `op.drawing_navigator()` wraps the Drafting Part Navigator / Drawing tree (Drawing → Sheet → views, Out of Date, Model History) with `rows()`, `sheets()`, `views()`, `context_menu()` and `context_action()`. `op.drafting_home()` exposes the six Home groups (Sheet / View / Dimension / Annotation / Table / Display) and every recorded command; `op.open_base_view()`, `op.open_projected_view()`, `op.open_update_views()`, `op.open_view_boundary()`, `op.open_secondary_geometry()` and `op.open_drafting_command(name)` wrap the docked command dialogs. See [`docs/nx-drafting.md`](docs/nx-drafting.md).
- **Extrude dialog objects** — `op.open_extrude()` returns an `ExtrudeDialog` whose `section`, `direction`, `limits.start` / `.end`, `boolean`, `draft`, `offset`, `settings` and `footer` objects wrap every control of the NX 2606 Extrude command. The objects look up labels in the docked dialog, open and read its menus, and perform real mouse/keyboard actions. See [`docs/nx-extrude-dialog.md`](docs/nx-extrude-dialog.md) for the method list and mode keys.
- **Revolve dialog objects** — `op.open_revolve()` returns a `RevolveDialog` whose `section`, `axis.vector` / `axis.point`, `limits.start` / `.end`, `boolean`, `offset`, `settings` and `footer` objects wrap every control of the NX 2606 Revolve command, including the separate Vector and Point dialogs and the icon-only vector/point method palettes. See [`docs/nx-revolve-dialog.md`](docs/nx-revolve-dialog.md) for the method list and mode keys.
- **Block dialog objects** — `op.open_block()` returns a `BlockDialog` whose `mode` (Origin and Edge Lengths / Two Points and Height / Two Diagonal Points), `origin` and `second_point` (`Specify Point` rows with the 15-method Point dialog), `dimensions` (Length / Width / Height), `boolean` (None / Unite / Subtract / Intersect and `Select Body`), `settings` (Associative Origin, Show Result), `footer` (OK / Apply / Cancel) and `dialog_options` (gear menu, favorites, Reset, Help, Close) wrap every control of the NX 2606 Block command. See [`docs/nx-block-dialog.md`](docs/nx-block-dialog.md).
- **Cylinder dialog objects** — `op.open_cylinder()` returns a `CylinderDialog` whose `type` (Axis, Diameter, and Height / Arc and Height), `axis` (`Specify Vector` with its icon-only quick palette and the 16-type Vector dialog, `Specify Point` with its quick palette and the 15-method Point dialog), `arc` (`Select Arc` / Reverse Direction), `dimensions` (Diameter / Height), `boolean` (None / Unite / Subtract / Intersect and `Select Body`), `settings` (Associative Axis, Show Result), `footer` (Show Result / OK / Apply / Cancel) and `dialog_options` (gear menu, favorites, Reset, Help, Close) wrap every control of the NX 2606 Cylinder command. See [`docs/nx-cylinder-dialog.md`](docs/nx-cylinder-dialog.md).
- **Cone dialog objects** — `op.open_cone()` returns a `ConeDialog` for the NX 2606 **Cone** command: `type` (Diameters and Height / Diameters and Half Angle / Base Diameter, Height and Half Angle / Top Diameter, Height and Half Angle / Two Coaxial Arcs plus `Show Shortcuts`), `axis` (the 16-type Vector quick palette/dialog and 15-method Point quick palette/dialog), `dimensions` (Base Diameter / Top Diameter / Height / Half Angle, depending on Type), `arcs` (`Base Arc` / `Top Arc` `Select Arc (n)` rows), `boolean` (None / Unite / Subtract / Intersect and the `Select Body` picker), `settings` (Associative Axis, Show Result), `footer` and `dialog_options` (Cone (Less)/(More), favorites, collapse, Reset, Help). See [`docs/nx-cone-dialog.md`](docs/nx-cone-dialog.md).
- **Sphere dialog objects** — `op.open_sphere()` returns a `SphereDialog` for the NX 2606 **Sphere** command: `type` (Center Point and Diameter / Arc plus `Show Shortcuts`), `center` (the `Specify Point` row with its 15-method Point quick palette/dialog), `dimensions` (Diameter), `arc` (`Select Arc (n)` for the Arc type), `boolean` (None / Unite / Subtract / Intersect and the `Select Body` picker), `settings` (Associative Center Point, Show Result), `footer` and `dialog_options` (Sphere (Less)/(More), favorites, collapse, Reset, Help). See [`docs/nx-sphere-dialog.md`](docs/nx-sphere-dialog.md).
- **Isocline Curve dialog objects** — `op.open_isocline_curve()` returns an `IsoclineCurveDialog` for the NX 2606 **Isocline Curve** command: `face` (`Select Face (n)` with the ten-rule picker HUD and clear/deselect), `direction` (Specify Vector quick palette and Vector dialog), `angle_mode` (Single / Multiple), `angle` (Angle; Interval / Start / End), `settings` (Associative, Optimize Curve and Distance Threshold, Advanced Curve Fit Method Degree and Segments / Degree and Tolerance / Auto Fit with Degree / Segments / Minimum Degree / Maximum Degree / Maximum Segments, Join Curves No / General, Distance Tolerance), `footer` (Preview, Show Result, OK, Apply, Cancel) and `dialog_options` (Less / More, favorites, Collapse Dialog, Reset, Help). See [`docs/nx-isocline-curve-dialog.md`](docs/nx-isocline-curve-dialog.md).
- **Intersection Curve dialog objects** — `op.open_intersection_curve()` returns an `IntersectionCurveDialog` for the NX 2606 **Intersection Curve** command (Curve tab > Derived group): `set1` / `set2` (`face` Select Face picker with the seven face rules, `plane` Specify Plane, `keep_selected`), `settings` (Associative, Advanced Curve Fit, Method Degree and Segments / Degree and Tolerance / Auto Fit, Degree, Segments, Minimum/Maximum Degree, Maximum Segments, Distance Tolerance), `preview`, `footer` (OK / Apply / Cancel) and `dialog_options` (gear menu, Less/More, Save Favorite As, Collapse Dialog, Reset, Help).  See `docs/nx-intersection-curve-dialog.md`.
- **Thread dialog objects** — op.open_thread() returns a ThreadDialog for the NX 2606 **Thread** command: 	ype (Symbolic / Detailed), 
ace (Select Cylinder), start (Select Start Object and Reverse Direction), input (Thread Table / Manual), standard (31 standards with a scrolling popup), size, match, cylinder_diameter, shaft_diameter, 	ap_drill_diameter, major_diameter, minor_diameter, pitch, ngle, details (Handedness, Number of Starts, Method, Taper), limit (Value / Full / Short of Full and Thread Length), settings (Hole/Shaft Size Preference, Extend Start, Preview, Show Result), 
ooter, dialog_options and the viewport hud. See [docs/nx-thread-dialog.md](docs/nx-thread-dialog.md).
- **Text dialog objects** — `op.open_text()` returns a `TextDialog` whose `type` (Planar / On Curve / On Face), `properties` (Text entry, Reference Text, Font, Script, Font Style, Use Kerning Spaces and the Character Spacing group with Font Gap Factor / At Caret Position), `frame` (Anchor Location, `Specify Point` with the Point dialog, `Specify CSYS` with the 19-type CSYS dialog and its icon quick palette, % Parameter, Reverse Character Direction), `dimensions` (Length / Height / W Scale / Lock Aspect Ratio / Shear), `print_mark` (Create Print Mark), `settings` (Associative / Join Curves / Create Bounding Box Curves), `on_curve` / `on_face` placement rows (Select Curve / Orientation Method; Select Face / Placement Method / Select Curve), `footer` (OK / Apply / Cancel) and `dialog_options` (the Text (Less) / (More) gear menu, favorites, Collapse Dialog, Reset, Help) wrap every control of the NX 2606 Text command. See [`docs/nx-text-dialog.md`](docs/nx-text-dialog.md).
- **Shell dialog objects** — `op.open_shell()` returns a `ShellDialog` whose `type`, `face`, `body`, `thickness`, `alternate`, `settings`, `footer` and `quick_edit` objects wrap every control of the NX 2606 Shell command: Open / Closed types, face rules and the `...` Options window, Alternate Thickness sets and List, Tangent Edges / Resolve Self-intersections / Tolerance settings, the gear menu and the Save Favorite As window. See [`docs/nx-shell-dialog.md`](docs/nx-shell-dialog.md).
- **Hole dialog objects** — `op.open_hole()` returns a `HoleDialog` for the separate top-level NX 2606 `Hole` window whose `type`, `form` / `hole_size`, `standard`, `size`, `fit`, `screw_type`, `screw_size`, `diameter`, `cbore`, `csink`, `taper`, `thread`, `chamfer`, `relief`, `position`, `direction`, `limit`, `boolean`, `settings`, `hole_series`, `footer` and `dialog_options` objects wrap the Hole command: six hole types, the Hole Size modes, counterbore / countersink / taper / thread fields, position and depth limits, the viewport `Infer Points` filter, gear menu and title-bar controls. See [`docs/nx-hole-dialog.md`](docs/nx-hole-dialog.md).
- **Subtract dialog objects** - `op.open_subtract()` returns a `SubtractDialog` whose `target` / `tool` selection rows, viewport `hud` (body filter dropdown and `...` Options), `settings` (Keep Target / Keep Tool / Tolerance), `preview`, `footer` (Show Result / OK / Apply / Cancel) and `dialog_options` (Subtract (Less) / (More), favorites, collapse, reset, Help) wrap every control of the NX 2606 Subtract command. See [`docs/nx-subtract-dialog.md`](docs/nx-subtract-dialog.md).
- **Delete Face dialog objects** - `op.open_delete_face()` returns a `DeleteFaceDialog` whose `type_list` (Face / Blend / Hole / Blend Size), `face` / `blend_face` / `hole_face` selection rows with the viewport `hud` (face filters + `...` Options), `find_clone`, `found`, `hole_group`, `blend_size_group`, `cap_face` (Cap Option, cap face, Specify Plane), `settings` (Heal / Delete Partial Blend / Setback / Allow Partial Delete / Face-Edge Blend Preference), `preview`, `footer` and `dialog_options` (Delete Face (Less) / (More), favorites, collapse, reset, Help) wrap every control of the NX 2606 Delete Face command. See [`docs/nx-delete-face-dialog.md`](docs/nx-delete-face-dialog.md).
- **Intersect dialog objects** - `op.open_intersect()` returns an `IntersectDialog` whose `target` / `tool` selection rows, viewport `hud` (body filter dropdown and `...` Options), `settings` (Keep Target / Keep Tool / Tolerance), `preview`, `footer` (Show Result / OK / Apply / Cancel) and `dialog_options` (Intersect (Less) / (More), favorites, collapse, reset, Help) wrap every control of the NX 2606 Intersect command. On this build the command is reached through Command Search (`Ctrl+Space`). See [`docs/nx-intersect-dialog.md`](docs/nx-intersect-dialog.md).
- **Through Curves (Loft) dialog objects** - `op.open_loft()` returns a `LoftDialog` whose `sections` (Select Curve or Point row, Specify Origin Curve, Add New Section, Section List), `continuity` (Apply to All, First/Last Section G0/G1/G2, Flow Direction), `alignment` (Preserve Shape, Alignment), `output` (Patch Type, Closed in V, Normal to End Sections, Construction), `settings` (Body Type, Split Output, Section Lofting, Rebuild, G0/G1/G2 Tolerance), `preview`, `footer` (Show Result / OK / Apply / Cancel) and `dialog_options` (Through Curves (Less) / (More), favorites, collapse, Reset, Help) wrap every control of the NX 2606 Through Curves command. On this build it is reached through Command Search (`Ctrl+Space`) as `Through Curves`. See [`docs/nx-loft-dialog.md`](docs/nx-loft-dialog.md).
- **Bridge Curve dialog objects** - `op.open_bridge_curve()` returns a `BridgeCurveDialog` whose `start_object` / `end_object` (Section / Object / Datum / Vector radio modes and the Select Curve / Select Object / Specify Vector row), `connectivity` (Start / End tabs, Continuity G0-G3, Position Location and % Value, Tangent / Perpendicular and Reverse Direction), `constraint_faces` (Select Face), `radius_constraint` (Method; disabled for curve sections), `shape_control` (Method: Tangent Magnitude / Depth and Skew / Template Curve with Start / End / Depth / Skew), `settings` (Associative, Use Nearest Point on Section, Distance Tolerance), `microposition` (Rate), `hud` (rule dropdown and Selection options), `footer` (OK / Apply / Cancel) and `dialog_options` (gear menu, Dialog Options Less / More, favorites, collapse, Reset, Help) wrap every control of the NX 2606 Bridge Curve command. See [`docs/nx-bridge-curve-dialog.md`](docs/nx-bridge-curve-dialog.md).
- **Through Curve Mesh dialog objects** - `op.open_through_curve_mesh()` returns a `ThroughCurveMeshDialog` whose `primary` / `cross` (Select Curve or Point row, Specify Origin Curve, Add New curve, curve list), `continuity` (Apply to All, First/Last Primary/Cross G0/G1/G2 and their Select Face rows), `spine` (Select Spine), `output` (Emphasis, Construction), `settings` (Body Type, Split Output along Boundary Curves, Rebuild, Intersection / G0 / G1 / G2 Tolerance), `preview`, `footer` (Show Result / OK / Apply / Cancel), `hud` (curve rule dropdown and options) and `dialog_options` (Through Curve Mesh (Less) / (More), favorites, collapse, Reset, Help) wrap every control of the NX 2606 Through Curve Mesh command. See [`docs/nx-through-curve-mesh-dialog.md`](docs/nx-through-curve-mesh-dialog.md).
- **Edge Blend dialog objects** - `op.open_edge_blend()` returns an `EdgeBlendDialog` whose `edge` (Select Edge, Add New Set, List, edge rules and the `...` Options), `continuity` (G1/G2), `shape` (Circular/Conic and Conic Method), `radius` (Radius / Rho / Boundary / Center), `variable_radius`, `corner_setback`, `stop_short`, `length_limit`, `overflow`, `settings`, `footer`, `quick_edit` and gear menu wrap every control of the NX 2606 Edge Blend command. See [`docs/nx-edge-blend-dialog.md`](docs/nx-edge-blend-dialog.md) for the method list and mode keys.
- **Face Blend dialog objects** - `op.open_face_blend()` returns a `FaceBlendDialog` whose `type` (Two-face / Three-face / Feature Intersection Edge), `faces` (Select Face 1/2, Select Middle Face, Select Edge, Reverse Direction), `hud` (face/edge filters and `...` Options), `cross_section` (Orientation, Width Method, Shape with all five forms, Radius Method, Radius and the mode-dependent fields), `width_limits`, `trim` (Trim Blend, Trim Body to Blend, Sew All Faces, Length Limit), `settings`, `footer`, `quick_edit` and gear menu wrap every control of the NX 2606 Face Blend command. See [`docs/nx-face-blend-dialog.md`](docs/nx-face-blend-dialog.md) for the method list and mode keys.
- **Studio Spline dialog objects** - `op.open_studio_spline()` returns a `StudioSplineDialog` whose `type` (Through Points / By Poles / Show Shortcuts), `point` (Specify Points / Poles, viewport picking), `constraints` (Continuity Type None / G1 / G2 / G3 / Symmetric Modeling, Specify Tangent, G1 Magnitude, G2 Radius, Inferred Type, List), `parameterization` (Degree, Matched Knot Position, Closed), `drawing` (Constrained to Plane, plane icons), `movement` (WCS / View / Vector / Plane / Normal, Project to Geometry), `extension` (Symmetric, Start / End None / By Value / By Point), `settings` (Proportional Update, Use Orientation Tool, Associative, Infer Preferences), `microposition` (Rate, Step Value) and `footer` (OK / Apply / Cancel) wrap every control of the NX 2606 Studio Spline command. See [`docs/nx-studio-spline-dialog.md`](docs/nx-studio-spline-dialog.md).
- **Sketch Rectangle dialog objects** - `op.open_rectangle()` returns a `RectangleDialog` for the NX 2606 sketch Rectangle command; `op.open_rectangle("Rectangle from Center")` and `op.open_rectangle("Rectangle by Three Points")` select its other two methods.  `location` (Specify Point or Draw Curve, real viewport clicks and the press-and-drag gesture), `width` / `height` / `angle` (value, unit, lock check box + padlock, the value menu with Measure / Formula / Function / Extended Text / Reference / recent values), `settings` (Create Reference Geometry), `footer` (Close) and `dialog_options` (the gear menu - method Less/More, Hide/Show Collapsed Groups, Save Favorite (As...), Collapse Dialog, Reset, Help - plus undo/help/close) wrap every control of the command. See [`docs/nx-rectangle-dialog.md`](docs/nx-rectangle-dialog.md).
- **Sketch Line dialog objects** - `op.open_line()` returns a `LineDialog` for the NX 2606 sketch **Line** command (Home > Curve > Line, shortcut `Z`); `op.open_line("Line From Midpoint")` selects the midpoint method (shortcut `O`). `location` (Specify Point or Draw Curve with real viewport clicks, drag and Ctrl+drag), `break_chain`, `length` / `angle` (value, unit, lock check box + padlock), `settings` (Chain Curves, Create Reference Geometry, Line Output Type: Segment Only / Add Infinite Line / Infinite Line Only), `shortcut_menu` (right-click rows Arc / Break Chain / Lock Length / Lock Angle / Chain Curves / Create Reference Geometry / Line Output Type), `footer` (Close) and `dialog_options` (gear menu, Reset, Help, Close) wrap every control of the command. See [`docs/nx-line-dialog.md`](docs/nx-line-dialog.md).
- **Sketch Mirror Curve dialog objects** - `op.open_mirror_curve()` returns a `MirrorCurveDialog` for the NX 2606 sketch **Mirror Curve** command (Home > Curve > Mirror): `curve` (Curve to Mirror / Select Curve, a viewport pick selects the connected chain, row icons `...` and the `Curve` pick button), `centerline` (Centerline / Select Centerline: line, edge, reference line or datum axis; arm the row before the pick), `settings` (Create Persistent Relation, Show Ends, Reference Geometry: Convert Input Curves to Reference, Convert Centerline to Reference, Create Reference Geometry), `hud` (selection rule HUD: Single Curve / Connected Curves / Tangent Curves / Curves in Group, and the `...` Options panel with Chain Between and Tangent Angle (Degrees)), `footer` (OK / Apply / Cancel) and `dialog_options` (Mirror Curve (Less) / (More), Save Favorite (As...), Collapse Dialog, Reset, Help, Reset / Help / Close icons). See [`docs/nx-mirror-curve-dialog.md`](docs/nx-mirror-curve-dialog.md).
- **Sketch Chamfer dialog objects** - `op.open_sketch_chamfer()` returns a `SketchChamferDialog` for the NX 2606 sketch **Chamfer** command (Home > Curve > Chamfer, or Ctrl+Space search `Chamfer`): `trim` (the `Trim Input Curves` check box), `method()` / `set_method()` / `method_menu()` (`Symmetric` / `Asymmetric` / `Offset and Angle`), `fields()` / `field(name)` (`Distance`, `Distance 1`, `Distance 2`, `Angle` numeric fields with `value()` / `point()` / `set()`), `units()`, `locked()`, `location` (`mode()`, `menu()`, `choose()`, `specify_point()`, `clear_point()`), `groups` / `toggle_group()`, `gear_menu()` / `gear_items()` / `reset()` / `help()`, `close_button` / `close()` / `close_x()` / `cancel()`, viewport picks (`pick`, `pick_first`, `pick_second`, `pick_location`) and `configure()` / `create(first_line, second_line, location_point)` for the three-pick flow (two lines, then the `Select object to infer point` help point, preview committed with Enter). See [`docs/nx-sketch-chamfer-dialog.md`](docs/nx-sketch-chamfer-dialog.md).
- **Sketch Polygon dialog objects** - `op.open_polygon()` returns a `PolygonDialog` for the NX 2606 sketch Polygon command: `center` / `size_point` (`Specify Point` rows with the Point dialog, the 15-method icon quick palette, typed WCS X/Y/Z and viewport picks), `sides` (3..513), `size_mode` (Inscribed Radius / Circumscribed Radius / Side Length; Side Length renames Radius to Length), `radius` / `rotation` (value, unit, lock box + padlock, value menu), `settings` (Create Persistent Relation), `footer` (Close), `dialog_options` (Polygon (Less) / (More), Save Favorite (As...), Collapse Dialog, Reset, Help, title-bar undo / help / close) and `hud` (Snap Options). No OK/Apply: the second point or Enter commits. See [docs/nx-polygon-dialog.md](docs/nx-polygon-dialog.md).
- **Sketch Ellipse dialog objects** - `op.open_ellipse()` returns an `EllipseDialog` for the NX 2606 sketch Ellipse command: `center` / `major_point` / `minor_point` (`Specify Point` rows with the Point dialog, the 12-icon quick palette and viewport picks), `major_radius` / `minor_radius` / `rotation` (value, unit, the NX value menu), `limits` (Closed, Start Angle, End Angle, Complement), `preview`, `footer` (Show Result / OK / Apply / Cancel), `groups` (Center / Major Radius / Minor Radius / Limits / Rotation collapsible objects), `dialog_options` (Ellipse (Less) / (More), Hide Collapsed Groups, Save Favorite (As...), Collapse Dialog, Reset, Help, title-bar undo / help / close) and `hud`. See [docs/nx-ellipse-dialog.md](docs/nx-ellipse-dialog.md).
- **Groove dialog objects** - `op.open_groove(type)` returns a `GrooveDialog` for the NX 2606 **Home > Base > More > Detail Feature > Groove** wizard: the type chooser (`Rectangular` / `Ball End` / `U Groove`), the placement stage (`Name`, `select_face(x, y)` with the modal `Face must be cylinder or conical` answer), the parameters stage (`diameter` / `width` / `ball_diameter` / `corner_radius`, per-type `values()`), the Position stage (`Name`, `position().identify_solid_face.open()` -> the separate `Identify Solid Face` window with `select_identify_face(x, y)`, `select_target_edge`, `underspecified()`, OK to accept the initial position, modal `Original face cannot be replaced.`) and the shared OK / Back / Cancel footer. See [docs/nx-groove-dialog.md](docs/nx-groove-dialog.md).
- **Emboss dialog objects** - `op.open_emboss()` returns an `EmbossDialog` for NX 2606 **Home > Base > More > Detail Feature > Emboss**: `section` / `face` selection rows with real viewport picks and OCR-read counts, the viewport HUD curve-rule and face-rule menus, `direction` (Specify Direction: vector dialog, lightning infer button and menu), `end_cap` (Geometry Plane of Section / Embossed Faces / Datum Plane / Selected Faces, Location Offset / Translate / In Place, Distance with its NX value menu and Datum Plane / Selected Faces rows), `draft` (From End Cap / From Embossed Faces / From Selected Face / From Selected Datum / From Section / None, draw-direction vector row, Angle field and value menu, angle list with Set All to Same Value, Draft Method Isocline / True / Surface Draft), `free_edge` (Draw Direction / Normal to Surface / User Defined and its Specify Direction vector row), `settings` (Convexity Mixed / Convex Pad / Concave Pocket, Approximate Offset Surface, Tolerance), `preview`, `footer` (Show Result / OK / Apply / Cancel), `dialog_options` (gear menu, Save Favorite As, Collapse Dialog, Reset, title-bar undo / help / close), group expand / collapse helpers and `alerts_text()` / `status_text()` for the NX validation messages. The Vector window is wrapped as `EmbossVectorDialog` with its type dropdown, Select Object row, Reverse Direction and OK / Cancel. See [docs/nx-emboss-dialog.md](docs/nx-emboss-dialog.md).
- **Offset Face dialog objects** - \op.open_offset_face()\ returns an \OffsetFaceDialog\ for the NX 2606 **Offset Face** command (Ctrl+Space search \Offset Face\): \ace\ (\Select Face (n)\, \select_at\), \hud\ (viewport face-rule dropdown with 8 rules: Single Face / Tangent Faces / Adjacent Faces / Face and Adjacent Faces / Feature Faces / Body Faces / Region Faces / Tangent Region Faces; ule()\, \set_rule()\, \confirm()\, and the \...\ Options window with Chain Between / Tangent Angle (Degrees) / Close), \offset\ (\Offset\ mm field, clear X, value menu with Measure... / Formula... / f(x) Function... / Extended Text... / Reference / recent values / Make Constant), \preview\, \ooter\ (Show Result / OK / Apply / Cancel) and \dialog_options\ (gear menu: Offset Face (Less)/(More), Dialog Options, Save Favorite, Save Favorite As..., Collapse Dialog, Reset, Help (F1)). See [docs/nx-offset-face-dialog.md](docs/nx-offset-face-dialog.md).
- **Offset Edge dialog objects** - `op.open_offset_edge()` returns an `OffsetEdgeDialog` for the NX 2606 **Offset Edge** (Synchronous Modeling, Ctrl+Space search `Offset Edge`): `edge` (`Select Edge (n)`, pick/count), `hud` (five rules Single Edge / Connected Edges / Tangent Edges / Feature Edges / Face Edges; popup rule menu; the `...` Options window with Chain Between / Tangent Angle (Degrees) / Close), `method` (Along Face / Along Plane of Edge), `change_face`, `reverse_direction`, `distance` and `unit`, `settings` (End Face Behavior Extend / Morph), `preview`, `show_result_button`, `footer` (OK / Apply / Cancel) and `dialog_options` (Offset Edge Less / More, Hide Collapsed Groups, Save Favorite, Save Favorite As..., Collapse Dialog, Reset, Help; favorites window). See [docs/nx-offset-edge-dialog.md](docs/nx-offset-edge-dialog.md).
- **Section Curve dialog objects** - `op.open_section_curve()` returns a `SectionCurveDialog` for the NX 2606 **Section Curve** command (Curve tab > Derived > More > Section Curve; command-search rows do not activate reliably): `mode` (Selected Planes / Parallel Planes / Radial Planes / Planes Perpendicular to Curve, Show/Hide Shortcuts, `mode()`, `set_mode()`), `object_to_section` (`Select Object (n)`; viewport face picks `pick(x, y)` and Part Navigator solid body `pick_body(name)`), `select_plane` (`Select Plane (n)`, existing datum planes), `specify_plane` (in-place planar face pick `activate()`/`pick_at(x, y)`, live `Distance` HUD `set_plane_distance(value)` / `commit_distance_hud()`, secondary Plane dialog `open_plane_dialog()`, quick shortcut popup `open_menu()`), `location` (Plane Location Start / End / Step), `radial` (Radial Axis `Specify Vector` Vector dialog, Point on Reference Plane `Specify Point` Point dialog, `location`), `perpendicular` (`Select Curve or Edge (n)`, Spacing, Start / End, Number of Copies), `settings` (Associative, Advanced Curve Fit, Join Curves No / Cubic / General / Quintic, Distance Tolerance, Method Degree and Segments / Degree and Tolerance / Auto Fit, Degree, Segments, Minimum/Maximum Degree, Maximum Segments), `footer` (Show Result / Undo Result, OK / Apply / Cancel) and `dialog_options` (Section Curve Less / More, Hide Collapsed Groups, Save Favorite, Save Favorite As..., Collapse Dialog, Reset, Help; Save Favorite As window). `read_state()`, `alert_text()` / `dismiss_alert()` (`No section curves or points created.`). See [docs/nx-section-curve-dialog.md](docs/nx-section-curve-dialog.md).
- **Variational Sweep dialog objects** - `op.open_variational_sweep()` returns a `VariationalSweepDialog` for the NX 2606 **Variational Sweep** command (Ctrl+Space search `Variational Sweep`; Home has no button): `section` (`Select Curve (n)`, HUD selection rule of seven values via `rule()` / `set_rule()`, `sketch_section()` which opens `SketchOnPathDialog`: Path, Plane Location %/value, Plane Orientation Normal to Path + Reverse Plane Normal, Sketch Orientation Method / Horizontal Reference / Reverse Direction, OK / Cancel), `limits` (`start`/`end`: mode `% Arc Length` / `Arc Length` / `Through Point`, `set_value()`, `pick_through_point(x, y)`), `secondary` (Add New Set + guide pick, Position Method, expression List, clear), `boolean` (`None` / `Unite` / `Subtract` / `Intersect` / `Sew`), `review` (Review Sections at Path Increments, Path Increment Method/value, Step), `settings` (Merge Faces if Possible, Show Sketch Dimensions, Re-Project Curves to Each Fitting Section, Fitting Section Method Automatic / User Specified + Number of Fitting Sections, Body Type Solid / Sheet, Distance/Angle Tolerance), `footer` (Preview, Show Result/Undo Result, OK/Apply/Cancel) and `dialog_options` (gear menu, Reset). See `docs/nx-variational-sweep-dialog.md`.
- **Resize Face dialog objects** - `op.open_resize_face()` returns a `ResizeFaceDialog` for the NX 2606 **Resize Face** command (Ctrl+Space search `Resize Face`): `face` (`Select Face (n)` row with `select_at` / `count` / `clear`, viewport rule dropdown whose only entry is `Single Face`), `hud` (`...` Options window with `Chain Between` disabled, `Tangent Angle (Degrees)` 0.5000 and `Close`), `face_finder` (`Results` / `Settings` / `Reference` tabs, `found` list, `Use Face Finder`, `Select Equal Radius`, `Select Symmetric` with box-correct pixel reads, Reference dropdown: Absolute - Work Part / Absolute - Displayed Part / WCS - Displayed Part / New CSYS), `diameter` (`Diameter` mm field, value menu Measure... / Formula... / f(x) Function... / Extended Text... / Reference / recent values / Make Constant), `footer` (Show Result / OK / Apply / Cancel) and `dialog_options` (gear menu: Resize Face (Less)/(More), Save Favorite, Save Favorite As..., Collapse Dialog, Reset, Help; `Save Favorite As` window with Level / Favorite Name / Description). See [docs/nx-resize-face-dialog.md](docs/nx-resize-face-dialog.md).
- **Draft Body dialog objects** - `op.open_draft_body()` returns a `DraftBodyDialog` for the NX 2606 **Draft Body** command (Ctrl+Space search `Draft Body`): `type` (`Edge` / `Face` and Show Shortcuts), `parting` (`Use Drafted Body as Parting Object` checkbox and `Select Parting Object (n)`), `draw_direction` (`Specify Vector` row with the inline 15-type `Vector` dialog, quick palette and clear), `face` (`Select Face (n)`), `hud` (seven face rules, Selection Scene Bar and the `...` Options window with Chain Between / Tangent Angle (Degrees) 0.5000 / Close), `stationary` (Edge type Location Above and Below / Above Parting Only / Below Parting Only, Select Edges above/below Parting), `angle` (degrees, default 10, with the NX value menu), `match` (Match Type Face None/To Isocline/Tangent to Face or Edge None/From Edges, Match Scope All/All but Selected, Repair Parting Edges None/With Fillet/With Lines and Fillet, Fillet Radius and Extreme Face Point Overrides Stationary), `move_faces` / `move_edges` accordions, `settings` (Draft Method Isocline Draft / True Draft, Tolerance), `preview`, `footer` (Show Result / OK / Apply / Cancel) and `dialog_options` (Draft Body Less/More, Hide/Show Collapsed Groups, Save Favorite, Save Favorite As..., Collapse Dialog, Reset, Help). The dialog is 322 px wide on the 1832 x 1026 UI; Apply creates a `Draft Body (n)` feature and keeps the dialog open. See [docs/nx-draft-body-dialog.md](docs/nx-draft-body-dialog.md).
- **Slot (Legacy) dialog objects** - `op.open_slot(type, through=False)` returns a `SlotDialog` for the NX 2606 **Slot (Legacy)** command (Ctrl+Space search `Slot` → `Slot (Legacy)`): `chooser()` (`Rectangular` / `Ball-End` / `U-Slot` / `T-Slot` / `Dove-Tail` plus the `Through Slot` check box), `select_type(name)`, `name()`, `placement()` (`Solid Face` / `Datum Plane` rows; `select_at` / `select_face` for the placement face and, for `through=True`, the starting and ending through faces), `parameters()` (Rectangular `Length` / `Width` / `Depth`; Ball-End `Ball Diameter` / `Depth` / `Length`; U-Slot `Width` / `Depth` / `Corner Radius` / `Length`; T-Slot `Top Width` / `Top Depth` / `Bottom Width` / `Bottom Depth` / `Length`; Dove-Tail `Width` / `Depth` / `Angle` / `Length`; a Through Slot omits `Length`), `reference()` (Horizontal / Vertical Reference rows `End Point` / `Solid Face` / `Datum Axis` / `Datum Plane` / opposite reference), `select_object()` (the `Select Object` pick window), `positioning()` (nine method icons `Horizontal` / `Vertical` / `Parallel` / `Perpendicular` / `Parallel at Distance` / `Angular` / `Point onto Point` / `Point onto Line` / `Line onto Line`, `reverse_normal`, footer), `method()` (method windows with `Identify Solid Face`, `ok()` and `pick`), `footer()` (OK / Back / Cancel), `prompt` / `warning` / `underspecified` / `message`, and the constants `SLOT_*` (types, fields, prompts, errors). See [`docs/nx-slot-dialog.md`](docs/nx-slot-dialog.md).
- **Pocket (Legacy) dialog objects** - `op.open_pocket(type)` returns a `PocketDialog` for the NX 2606 **Pocket (Legacy)** command (Ctrl+Space search `Pocket (Legacy)`): `chooser()` (`Cylindrical` / `Rectangular` / `General`), `select_type(name)`, `name()`, `placement()` (`Solid Face` / `Datum Plane` rows, `select_at`), `parameters()` (Cylindrical `Pocket Diameter` / `Depth` / `Floor Radius` / `Taper Angle`; Rectangular `Length` / `Width` / `Depth` / `Corner Radius` / `Floor Radius` / `Taper Angle`), `positioning()` (nine method icons `Horizontal` / `Vertical` / `Parallel` / `Perpendicular` / `Parallel at Distance` / `Angular` / `Point onto Point` / `Point onto Line` / `Line onto Line`, `reverse_normal`, footer), `method()` (method windows, `Horizontal Reference` rows, `Set Arc Position` `End Point` / `Arc Center` / `Tangent Point`, target picks, `Identify Solid Face`, footer), `footer()` and `general()` (the separate `General Pocket` panel with `Filter`, `Outline Alignment Method`, three radius fields with `Constant` method rows, `Reverse Pocket Region` / `Attach Pocket` / `Confirm Upon Apply` check boxes and `OK` / `Apply` / `Cancel`). See [`docs/nx-pocket-dialog.md`](docs/nx-pocket-dialog.md).
- **Boss (Legacy) dialog objects** - `op.open_boss()` returns a `BossDialog` for the NX 2606 **Boss (Legacy)** command (legacy command: Ctrl+Space search `Boss (Legacy)`): `placement` (placement face then placement point via real viewport clicks), `target_solid` (Target Solid step), `filter` (Any / Face / Datum Plane), `diameter` / `height` / `taper_angle`, `reverse_side` (`BossReverseSide`: `enabled()`, `press()`, `toggle()`; enabled only for a datum plane), `footer` (OK / Apply / Cancel), `positioning` (the six methods Horizontal / Vertical / Parallel / Perpendicular / Point onto Point / Point onto Line, the Horizontal / Vertical Reference chooser rows, `select_reference_at`, `select_target_at`, `expression` for the Current Expression value and OK / Apply / Back / Cancel), `prompt()` / `warning()` for the status bar and `dialog_options` (gear menu with Collapse Dialog / Help). See [`docs/nx-boss-dialog.md`](docs/nx-boss-dialog.md).
- **Sweep Along Guide dialog objects** - `op.open_sweep_along_guide()` returns a `SweepDialog` whose `section` / `guide` (`Select Curve (n)` chain rows with `select_at`, `accept_pick`, `clear`, `count` and the `Infer Curves` HUD), `offsets` (First Offset / Second Offset), `boolean` (None / Unite / Subtract / Intersect plus the conditional `Select Body (n)` target), `settings` (Body Type Solid/Sheet, Chaining Tolerance, Distance Tolerance), `preview`, `footer` (Show Result / OK / Apply / Cancel), `dialog_options` (Sweep Along Guide (Less) / (More), Hide/Show Collapsed Groups, favorites, Collapse Dialog, Reset, Help) and `hud` wrap every control of the NX 2606 Sweep Along Guide command. See [`docs/nx-sweep-dialog.md`](docs/nx-sweep-dialog.md).
- **Offset 3D Curve dialog objects** - `op.open_offset_curve()` returns an `OffsetCurveDialog` whose `curve` (Select Curve row with the Curve Rule HUD, its rule menu, chain toggles and `...` Options window), `direction` (the required `Specify Vector` row, vector palette, axes and full Vector dialog), `offset` (`Distance`, `Reverse Side`), `settings` (`Associative`, `Advanced Curve Fit` with Method / Degree / Segments, `Join Curves`, `Distance Tolerance`), `footer` (Preview / Show Result / OK / Apply / Cancel) and `dialog_options` (gear menu, Save Favorite As, Collapse Dialog, Reset, Help, Close) wrap every control of the NX 2606 Offset 3D Curve command. See [`docs/nx-offset-curve-dialog.md`](docs/nx-offset-curve-dialog.md).
- **Face Curvature Analysis dialog objects** - `op.open_face_curvature()` returns a `FaceCurvatureDialog` whose `type` (Gaussian / Absolute / Minimum / Maximum / Mean / Normal / Sectional / U / V), `target` (Select Face row) with the viewport `hud` (six face rules and the `...` Options window with Chain Between / Tangent Angle), `normals` (Reverse All / Select Target to Reverse), `normal` (Vector / Orientation direction and the Specify Vector row with clear / Vector dialog / infer / palette), `sectional` (Plane / Orientation), `display` (Color Plot / Contours / Both, Show Zero Contour, Number of Contour, Contour Shift %, Scaling Linear / Log / Area, Range %, Center %), `settings` (Contour Refinement, Display Resolution), `footer` (OK / Apply / Cancel) and `dialog_options` (Analysis (Less) / (More), Save Favorite, Save Favorite As..., Collapse Dialog, Reset, Help) wrap every control of the NX 2606 Face Curvature Analysis command. See [`docs/nx-face-curvature-dialog.md`](docs/nx-face-curvature-dialog.md).
- **Sew dialog objects** - `op.open_sew()` returns a `SewDialog` whose `type` (Sheet / Solid plus Show Shortcuts), `target` / `tool` (`Select Sheet Body (n)` in Sheet type, `Select Face (n)` in Solid type, with the `Single Body` rule HUD and its Chain Between / Tangent Angle Options window), `sheet_boundaries` (Boundary Display None / Temporary / Persistent), `settings` (Keep Target, Keep Tool, Optimize Faces, Check Tangency, Body Type Solid / Sheet, Tolerance), `common_faces` (Search Common Faces in Solid type), `footer` (Preview, Show Result, OK, Apply, Cancel) and `dialog_options` (Sew (Less) / (More), collapsed groups, favorites, Collapse / Expand Dialog, Reset, Help) wrap every control of the NX 2606 Sew command. See [`docs/nx-sew-dialog.md`](docs/nx-sew-dialog.md).
- **Simple Interference dialog objects** - `op.open_simple_interference()` returns a `SimpleInterferenceDialog` whose `first_body` / `second_body` (`Select Body (n)` rows; the first pick advances to the second), `resulting` (Resulting Object: Highlighted Face Pairs / Interference Body), `faces` (Faces to Highlight: First Pair Only / Cycle Through All Pairs, only for Highlighted Face Pairs), `footer` (OK / Apply / Cancel), `message()` (the modal `There are no interfering faces.` box) and `dialog_options` (Simple Interference (Less) / (More), favorites, Collapse Dialog, Reset, Help, Close) wrap every control of the NX 2606 Simple Interference command. The command remembers the last Resulting Object and body picks between invocations. See [`docs/nx-simple-interference-dialog.md`](docs/nx-simple-interference-dialog.md).
- **Mass Analysis dialog objects** - `op.open_mass_analysis()` returns a `MassAnalysisDialog` for the NX 2606 **Mass using Curves and Sheets** command (Analysis > Mass Properties > More, or Ctrl+Space search): `solid_types()` / `choose_type()` (Rotate About XC / Rotate About YC / Project Along ZC / Bounded by Sheets / Thin Shell), `step()`, `density`, `start_zc`, `end_zc`, `tolerance`, `accuracy`, `choose_boundary_method()` (Permanent / Temporary), footer `next()` / `back()` / `cancel()` and `boundary()` for the following `3D Analysis` window (`name` / `set_name`, `rows`, `permanent_rows`, `choose`, `prompt`, OK / Back / Cancel). See [`docs/nx-mass-analysis-dialog.md`](docs/nx-mass-analysis-dialog.md).
- **Measure dialog objects** - `op.open_measure()` returns a `MeasureDialog` for the NX 2606 **Measure** command (Analysis tab > Measure): `object_type` (`Object` / `Point` / `Vector` / `Object Set` / `Point Set` / `CSYS`), `method` (`Free` / `Pairs of Objects` / `Chain of Objects` / `From Reference Object`), `selection` (`Select Object (n)` slot, prompt, viewport pick), `list` (picked rows with their selection rule and the Remove / Move Up / Move Down buttons), `results` (`Displaying n of m measurements` and the floating result rows), `filter` (the seven Result Filter buttons Distance / Curve/Edge / Angle / Face / Body / Extreme / Others and their on/off background), `settings` (Hints / Settings and the ten Setting rows incl. Reference CSYS), `footer` (OK / Apply / Cancel) and `options` (gear menu, Collapse Dialog, Reset, Help). See [`docs/nx-measure-dialog.md`](docs/nx-measure-dialog.md).
- **Extend Sheet dialog objects** - `op.open_extend_sheet()` returns an `ExtendSheetDialog` for the NX 2606 **Surface > Combine > Extend Sheet** command: `edge` (`Select Edge (n)` row) with the viewport `hud` (seven edge rules, the `...` Options window with Chain Between / Tangent Angle) and `edge.select_at`, `limit` (`Offset` / `Until Selected`), `offset` (distance in mm), `face` (`Select Face (n)` when Limit = Until Selected), `settings` (Surface Extension Shape Natural Curvature / Natural Tangent / Mirrored, Edge Extension Shape Automatic / Tangent / Orthogonal, Body Output Extend Original Sheet / Extend as New Face / Extend as New Sheet, Copy Original Body, Tolerance), `footer` (Preview / Show Result / OK / Apply / Cancel) and `dialog_options` (gear menu incl. Extend Sheet (Less) / (More), Reset, Undo, Help, Close). See [`docs/nx-extend-sheet-dialog.md`](docs/nx-extend-sheet-dialog.md).
- **Fill Surface dialog objects** - op.open_fill_surface() returns a FillSurfaceDialog for the NX 2606 **Surface > Base > Fill Surface** command (Ctrl+Space Fill Surface): oundary (Select Curve (n) row, the nine curve rules and the ... Options window with Chain Between / Tangent Angle, and the Curve / Continuity table with its right-click G0 / G1 / G2 / Delete menu), shape_control (Method: None / Fullness / Fit to Curves / Fit to Facet Body, with ullness Control Point Offset + unit combo + slider, it_curves interior Select Curve row, and acet Select Facet Body row + Area of Control / Attraction sliders + Maximum / Average Error readouts), settings (Patch into Part, Default Edge Continuity, G0 Tolerance), ooter (Preview / Show Result / OK / Apply / Cancel) and dialog_options (gear menu, Dialog Options style submenu, Save Favorite As, Collapse Dialog, Reset, Help, title-bar undo/help/close). See [docs/nx-fill-surface-dialog.md](docs/nx-fill-surface-dialog.md).
- **I-Form dialog objects** – `op.open_iform()` returns an `IFormDialog` for the NX 2606 **Surface > Edit > I-Form** command: `face` (`Select Face (n)` with the `Single Face` HUD, Results / Settings / Reference tabs, the face finder results, Use Face Finder / Select Symmetric / Select Offset and the Reference choice), `iso_curve` (Direction U/V, Location Uniform / Through Points / Between Points, Number), `shape` (Insert Handle Uniform / Through Points / Between Points, Number, Select Iso Curves, Edit Iso Curves, Linear Transition, Move Handle along Curve and the handle Direction fold WCS / View / Vector / Plane / Normal), `surface_shape` (Local / Global), `boundary` (Apply to All and U-min / U-max / V-min / V-max = G0 / G1 / G2 / Free), `settings` (Keep Parameterization, Extraction Method Original / Minimum Bounded / Fit to Boundary, Extract Tolerance), `microposition` (Rate checkbox + slider, Step Value), `footer` (OK / Apply / Cancel) and `dialog_options` (gear menu, Undo, Help, Close). `Apply` creates an IForm feature. See [`docs/nx-i-form-dialog.md`](docs/nx-i-form-dialog.md).
- **Studio Surface dialog objects** - `op.open_studio_surface()` returns a `StudioSurfaceDialog` for the NX 2606 **Surface > Base > Studio Surface** command: `sections` / `guides` (`Select Curve (n)` rows, `Specify Origin Curve`, `Add New Section` / `Add New Guide` (+), `Section List` / `Guide List` with `list_names()`), `continuity` (Apply to All, First/Last Section and First/Last Guide G0/G1/G2 plus their `Select Face (n)` rows, Flow Direction), `output` (Alignment, Transition Control, Switch Strings), `settings` (Body Type, Split Output along Boundary Curves, Single Selection, Rebuild, Tolerance group with G0/G1/G2/Intersection), `preview`, `footer` (Show Result / OK / Apply / Cancel), `dialog_options` (gear menu: Studio Surface (Less)/(More), Hide Collapsed Groups, Save Favorite, Save Favorite As..., Collapse Dialog, Reset, Help (F1)) and `hud` (the ten viewport curve rules and `...` options). See `docs/nx-studio-surface-dialog.md`.
- **Reflection Analysis dialog objects** - `op.open_reflection_analysis()` returns a `ReflectionAnalysisDialog` for the NX 2606 **Analysis > Face Shape > Reflection** command (window `Reflection Analysis`): `type` (Line Images / Scene Images / Image From File plus `show_shortcuts()`), `target` (`Select Face or Facet Body (n)`, `select_at(x, y)`), `image` (Black Lines / Black and White Lines / Colored Lines, Number of Lines, Line Orientation, Line Thickness, Scene Image thumbnails, `select_image_file()`), `image_orientation` (Move Horizontal / Move Vertical / Rotate and `slide_to(fraction)`), `face_normals` (Reverse Face Normal, Specify Interior Position, Restore All Face Normals), `settings` (Face Reflectivity, Image Size, Display Resolution, Show Facet Edges), `footer` (OK / Apply / Cancel) and `dialog_options` (gear menu, Reset, Help, Close). See [`docs/nx-reflection-analysis-dialog.md`](docs/nx-reflection-analysis-dialog.md).
- **Assembly helpers** — `set_application(op, "Assemblies")` ticks the add-on application in the title-bar dropdown, `open_navigator(op, "Assembly Navigator")` clicks the calibrated resource-bar icon, and `add_component_from_loaded(op, "base.prt", location="WCS", fix=True)` runs **Add Component** through its docked panel (Loaded Parts list → Assembly Location → OK → Create Fix Constraint). The individual steps (`open_add_component`, `load_loaded_part`, `set_assembly_location`, `confirm_add_component`, `answer_fix_constraint`) can also be recorded one at a time. The full Add Component panel (Part to Place / Loaded Parts / Location / Placement / Settings / footer) is wrapped as `op.open_add_component_dialog()` -> `AddComponentPanel`; see [`docs/nx-add-component-dialog.md`](docs/nx-add-component-dialog.md) and [`docs/nx-assembly-parity.md`](docs/nx-assembly-parity.md).
- **Assembly Navigator and Assemblies ribbon tab objects** — `op.open_assembly_navigator()` returns an `AssemblyNavigator` for the NX 2606 left-docked tree: `rows()` (kind `sections` / `component` / `constraint` / `constraints_folder`), `component_names()`, `constraint_rows()`, `root_row()`, `select()`, `expand()` / `collapse()`, `context_menu()` / `context_action()` (component, root, constraint, Constraints folder, Sections folder and blank-area menus), the recorded `ASSEMBLY_NAVIGATOR_OPTIONS` and `ASSEMBLY_NAVIGATOR_COLUMNS` catalogs (`options_menu()`, `columns()`), `toggle_visibility()` (row checkbox), `rename()`, `properties()` (the `Component Properties` window) and the `preview()` / `dependencies()` accordions. `op.assemblies_tab()` returns an `AssembliesTab` with the recorded group/command inventory (`GROUPS`, `commands()`), the five `More` dropdowns (`more_menu(group)`), the Joints and Couplers gallery (`gallery()`) and `activate()` / `click_command()` / `close_command()` (command panels are not closed by Esc). See [`docs/nx-assembly-navigator.md`](docs/nx-assembly-navigator.md).
- **Part Navigator objects** — `op.part_navigator()` opens the NX 2606 left-docked **Part Navigator** (resource-bar icon) and returns a `PartNavigator`: `rows()` / `features()` / `feature_names()` (top nodes `History Modeling Mode`, `Model Views`, `Cameras`, `Model History` and the feature rows `Datum Coordinate System (0)`, `Cylinder (n)`, `Sketch (n)`, `Extrude (n)` …), `select()` / `add_select()` (Ctrl+click), `expand()` / `collapse()` / `toggle_expand()`, the row eye checkbox `toggle_visibility()` (Feature Check Box Action = Hide), the feature context menu `context_menu()` / `context_action()` / `submenu()` (Hide, Hide Parents, Edit Parameters, Edit with Rollback, Suppress, Reorder Before/After, Feature Group, Replace, Assign Feature Color, Show Dimensions, Make Current Feature, Extract Body Here, Select Whole Branch, Filter, Copy, Delete, Rename, Browse, Information, Properties) with row actions `edit()` (double-click), `make_current()`, `make_last_current()`, `suppress()` / `unsuppress()`, `rename()`, `information()`, `show_dimensions()`, `select_whole_branch()`, `edit_with_rollback()`, `extract_body_here()`, `assign_feature_color()`, `add_to_group()`; the navigator (blank-area) menu `menu_items()` / `menu_action()` / `menu_submenu()` (Find Current Feature, Make Last Feature Current, Clear Information/ Warning Alerts, Timestamp Order, Apply Filter, Remove Top Nodes, Use Filter, Filter Settings..., Export to Browser/Spreadsheet, Columns, Properties); the `Columns` column manager (`columns()`, `toggle_column()`), `use_filters()`, `apply_filter()`, `remove_top_node()`, the footer panels (`search_panel()` with input / autocomplete / submit / next / previous / clear, `open_dependencies()` / `dependency_rows()`, `open_details()` / `details_rows()`, `open_preview()` / `preview_text()`), the `Part Navigator Properties` dialog (`properties()` -> `PartNavigatorPropertiesDialog`: tabs General/Columns, labels, `set_option()`, OK/Apply/Cancel) and the `Filters` dialog (`filter_settings()` -> `FiltersDialog`: Current/Saved, criteria, Add Filter By, Close). `maximize()` / `restore()` / `close()` control the docked panel. See [`docs/nx-part-navigator.md`](docs/nx-part-navigator.md).
- **New Parent Assembly command object** — `op.open_new_parent_assembly()` clicks the NX 2606 **Assemblies > Base > New Parent Assembly** ribbon command (a command with *no dialog*), waits for the new `assembly1.prt` tab and returns a `NewParentAssembly` object: `previous` / `tabs` (open `*.prt` tabs before and after), `created` (`assembly1.prt`, then `assembly2.prt` when stacked), `status` (`Displayed part successfully added on original layer`), `result` (`NewParentAssemblyResult`), `run()` / `invoke()` and `tabs()` / `status()`. The helper enables the Assemblies add-on application when its ribbon tab is missing and falls back to the Ctrl+Space command search. See [`docs/nx-new-parent-assembly.md`](docs/nx-new-parent-assembly.md).
- **New Component dialog objects** — `op.open_new_component()` returns a `NewComponentDialog` for the NX 2606 **Assemblies > Base > New Component** panel: `select_object` (`Select Object (n)` viewport picker), `add_defining_objects`, `component_name`, `reference_set` (Model ("MODEL") / Entire Part / Other, plus the conditional `reference_set_name`), `layer_option` (Original / Work / As Specified, plus the conditional `layer`), `component_origin` (WCS / Absolute / New CSYS, plus the required `specify_csys` row with `infer()` / `palette()`), `delete_original_objects`, the `object_group` / `component_properties` folds, `footer.ok()` / `footer.cancel()` (no Apply; OK keeps the panel open) and the `dialog_options` gear menu. `NamePartsDialog.current(op)` wraps the **Name Parts** dialog raised when saving an assembly with new parts (`rows()`, `name` / `folder`, `set_name()`, `set_folder()`, `ok()` / `cancel()`). See [`docs/nx-new-component.md`](docs/nx-new-component.md).
- **Pick component (selection row + HUD) objects** - `op.pick_component("Select Curve", window=dlg.window)` returns a `PickComponent` for any `Select ... (n)` row of an NX command dialog: `rows()` / `row()` / `prompt()` / `count()` / `is_set()` / `is_active()` / `background()` / `status()` / `activate()`, the picking gestures `select_at(x, y)` / `deselect_at(x, y)` (Shift+click) / `toggle_at(x, y)` / `clear()` (empty-viewport click clears the active row), and `hud()` -> `PickHud` with `current()` / `rules()` / `set_rule(name)` / `options()` (the `...` window: Chain Between / Tangent Angle) / `collapsed()` / `expand()`. `op.pick_rows()` lists every visible pick row. The rule lists are `PICK_CURVE_RULES` (Single Curve ... Infer Curves), `PICK_BODY_RULES` (Single Body / Feature Bodies / Bodies in Group) and `PICK_FACE_RULES`. See [`docs/nx-pick-component.md`](docs/nx-pick-component.md).
- **Label-addressed fields** — `find_ocr_line("Boolean")` returns the OCR line and its screen coordinates after removing whitespace from both sides (Windows OCR splits labels into `Boolea n`), preferring an exact label over a header that merely contains it; `set_number_field("Diameter", 220)` locates the label and fills the value field to its right. Dialogs can move or grow between steps without editing hard-coded coordinates.
- **Pixel measurement** — `measure.read_png` decodes the PNG the capture path already writes, `row_runs` / `col_runs` report runs of dominant colour (panel borders, title bars, row bands) and `find_color_box` returns the bounding box of a colour. `nxoperator measure shot.png --axis rows --region 393,239,333,680` reads a dialog's geometry back without a manual inspection; `--color 240,195,165` finds the selected-row fill.
- **Recorder** — `record(label, note)` writes a numbered screenshot and a JSON timeline; `render_markdown` turns the timeline into a step-by-step document with images.
- **CLI** — one-shot actions for quick inspection: `nxoperator windows`, `nxoperator shot`, `nxoperator click`, `nxoperator key`, `nxoperator search`, `nxoperator ocr`.

- **Move Face dialog objects** — `op.open_move_face()` returns a `MoveFaceDialog`
  for the NX 2606 **Move Face** command: `face` (`Select Face (n)` row,
  Find Clone / Find Related Face, the Found / Settings / Reference tabs with
  the seven related-face filters and the Reference dropdown), `transform`
  (`Motion` with all ten modes, dynamic `Specify ... Vector / Point / CSYS`
  rows, Distance, Angle, Reference and Delta XYZ values), `settings`
  (Move Behavior, Overflow Behavior, Step Face, Preview), `footer`,
  `dialog_options` and the standard Vector / Point dialogs opened from the
  vector and point rows. See [`docs/nx-move-face-dialog.md`](docs/nx-move-face-dialog.md).
- **Move Object dialog objects** - `op.open_move_object()` returns a
  `MoveObjectDialog` for the NX 2606 **Move Object** command: `objects`
  (`Select Object (n)` multi-select), `transform` (Motion with all ten modes,
  the dynamic Vector / Point / CSYS rows and their standard dialogs, Distance
  / Angle / Delta XYZ values, Reference, Specify Orientation and Move Handles
  Only), `result` (Move Original / Copy Original, Layer Option, divisions and
  Number of Non-associative Copies), `settings` (Move Parents, Associative,
  Update Dependent Features, Create Trace Lines), `preview`, `footer` and
  `dialog_options` (gear menu, Reset, Collapse Dialog, Help, Close). See
  [`docs/nx-move-object-dialog.md`](docs/nx-move-object-dialog.md).
- **Pull Face dialog objects** — `op.open_pull_face()` returns a `PullFaceDialog`
  for the NX 2606 **Pull Face** command: `face` (`Select Face (n)` row and the
  viewport `Single Face` / `Region Boundary Faces` rule HUD, its `Chain
  Between` / `Tangent Angle` Options window and scene-bar menu), `transform`
  (`Motion` with Distance / Distance between Points / Radial Distance / Point
  to Point plus `Show Shortcuts`, the dynamic `Specify Vector` / origin /
  measurement / axis / from / to point rows with the standard Vector and Point
  dialogs, Distance, and the vector reverse icon), `preview`, `footer`
  (Show Result / OK / Apply / Cancel) and `dialog_options` (Pull Face
  (Less)/(More), Save Favorite (As), Collapse Dialog, Reset, Help). See
  [`docs/nx-pull-face-dialog.md`](docs/nx-pull-face-dialog.md).
- **Resize Blend dialog objects** - `op.open_resize_blend()` returns a
  `ResizeBlendDialog` for the NX 2606 **Resize Blend** command: `face`
  (`Select Blend Face (n)` row, the viewport `Single Face` /
  `Connected Blend Faces` / `All Blend Faces` rule HUD with its `Chain
  Between` / `Tangent Angle` Options window, `Find Clone`, and the
  Found / Settings / Reference tabs), `radius` and the floating Radius
  quick-edit popup, `footer` (Preview / Show Result / OK / Apply / Cancel)
  and the title-bar gear menu. See
  [`docs/nx-resize-blend-dialog.md`](docs/nx-resize-blend-dialog.md).
- **Scale Body dialog objects** - `op.open_scale_body()` returns a
  `ScaleBodyDialog` for the NX 2606 **Home > Base > More > Scale Body**
  command: `type` (Uniform / Axisymmetric / Non-uniform plus Show Shortcuts),
  `body` (`Select Body (n)`, the viewport `Single Body` HUD, its Options
  window and scene-bar menu), `point` / `vector` / `csys` (the Specify
  Point / Vector / CSYS rows with their Point, Vector and CSYS dialogs and
  icon quick palettes), `factor` (Uniform, Along Axis / Other Directions or
  X/Y/Z Direction fields and their slider), `preview`, `footer` (Show
  Result / OK / Apply / Cancel) and `options` (gear menu, Reset, Help,
  Collapse / Expand).  `sb.message()` reads a validation message box.  See
  [`docs/nx-scale-body-dialog.md`](docs/nx-scale-body-dialog.md).
- **Extract Geometry dialog objects** - `op.open_extract_geometry()` returns
  an `ExtractGeometryDialog` for the NX 2606 **Home > Base > More > Copy >
  Extract Geometry** command: `type` (Composite Curve / Point / Datum /
  Sketch / Face / Region of Faces / Body / Mirror Body plus Show Shortcuts
  and its five quick-pick icons), `face` (Face Option and Select Face /
  Select Body), `region` (Seed Face, Boundary Faces, Region Options),
  `curve` (Select Curve, Specify Origin Curve and the curve rule HUD),
  `point` / `datum` / `sketch` / `body` / `mirror` (their Select rows, the
  body rule HUD, Mirror Plane, Feature and Show Result), `settings` (all
  shared check boxes and dropdowns such as Associative, Hide Original,
  Surface Type, Input Curves, Join Curves, Distance Tolerance, CSYS Display
  Scale and Feature), `footer` (OK / Apply / Cancel) and `dialog_options`
  (gear menu, Save Favorite (As), Collapse Dialog, Reset, Help and Close).
  See [`docs/nx-extract-geometry-dialog.md`](docs/nx-extract-geometry-dialog.md).

- **Split Body dialog objects** - `op.open_split_body()` returns a
  `SplitBodyDialog` for the NX 2606 **Home > Base > More > Trim > Split
  Body** command: `target` (Select Body plus the viewport body-rule HUD,
  Options and shortcut menu), `tool_option` (Face or Plane / New Plane /
  Extrude / Revolve), `tool` (Select Face or Plane plus the face-rule HUD),
  `specify_plane` (Specify Plane, the quick-plane palette and the secondary
  Plane dialog with all fifteen types), `section` (Select Curve, the sketch
  and curve-rule icons, the curve-rule HUD with the Stop at Intersection /
  Follow Fillet / Chain within Feature toggles and Options),
  `direction` / `axis_vector` / `axis_point` (Specify Vector / Specify Point
  rows, method palettes and the Vector / Point dialogs), `settings`
  (Tolerance, Keep Imprinted Edges, Show Result), `footer` (OK / Apply /
  Cancel), `dialog_options` (Split Body (Less) / (More), Hide/Show
  Collapsed Groups, Save Favorite (As), Collapse Dialog, Reset, Help) and
  `message()` for the `Tool body completely outside target body.` box.
  See [`docs/nx-split-body-dialog.md`](docs/nx-split-body-dialog.md).
- **Ruled (Ruled Surface) dialog objects** - `op.open_ruled()` returns a
  `RuledDialog` for the NX 2606 **Surface > Base > More > Mesh > Ruled**
  command: `section1` / `section2` (Select Curve or Point / Select Curve
  rows, the curve-rule HUD with the nine rules, Stop at Intersection, More,
  Snap Point and the Specify Origin Curve rows), `alignment` (Preserve
  Shape, the seven Alignment methods and their extra rows: By Points,
  Distance, Angle, Spine Curve, Developable with its two filler types),
  `settings` (Body Type, Split Output along Boundary Curves, G0 (Position),
  Preview, Show Result), `footer` (OK / Apply / Cancel) and
  `dialog_options` (Ruled (Less) / (More), collapsed groups, favorites,
  Collapse Dialog, Reset, Help).  See
  [`docs/nx-ruled-dialog.md`](docs/nx-ruled-dialog.md).
- **Delete Body dialog objects** - `op.open_delete_body()` returns a
  `DeleteBodyDialog` for the NX 2606 **Home > Base > More > Trim > Delete
  Body** command: `group` (collapsible Body to Delete group), `body_to_delete`
  / `body_to_keep` (`Select Body (n)` rows; Keep lists exceptions among the
  bodies selected to delete and stays disabled until Delete has a body,
  `select_at`, `deselect_at` Shift+click), `footer` (Show Result / OK /
  Apply / Cancel), `hud` (body rule Single Body / Feature Bodies / Bodies in
  Group and the `...` Options window with Chain Between / Tangent Angle),
  `dialog_options` (Delete Body (Less)/(More), Dialog Options, Save Favorite
  (As), Collapse Dialog, Reset, Help) and `status()`.  See
  [`docs/nx-delete-body-dialog.md`](docs/nx-delete-body-dialog.md).
- **Rib dialog objects** - `op.open_rib()` returns a `RibDialog` for the NX
  2606 **Rib** command (Ctrl+Space search `Rib`): `target` / `section`
  (`Select Body (n)` / `Select Curve (n)` rows; `section_select_curves()` and
  `section_sketch()` drive the two Section intent buttons; `section_intent()`
  reads which one is active), `walls`
  (Perpendicular / Parallel to Section Plane, Reverse Rib Side),
  `dimension` (Symmetric / Asymmetric), `thickness`, `combine` (Combine Rib
  with Target; the checkbox glyph is clicked directly), `cap` (Geometry From
  Section / From Selected, Offset, face selection), `draft` (Draft None /
  From Cap, Angle), `footer` (Preview, Show Result, OK,
  Apply, Cancel), `hud` (body rule and Feature Curves), `dialog_options`
  (Rib (Less)/(More), Save Favorite, Collapse Dialog, Reset, Help),
  `message()` / `dismiss_message()` for the modal "The target cannot properly
  cap the open profile smart volume." validation.  See
  [`docs/nx-rib-dialog.md`](docs/nx-rib-dialog.md).
- **Make Coaxial dialog objects** - `op.open_make_coaxial()` returns a
  `MakeCoaxialDialog` for the NX 2606 **Home > Synchronous Modeling > More >
  Relate > Make Coaxial** command: `motion_face` (a cylindrical / conical /
  toroidal face), `stationary_face` (a face or a datum axis), `motion_group`
  (the seed motion face plus added faces), `results` / `face_finder` /
  `reference` for the Face Finder tabs (Found groups such as `Coaxial`,
  `Use Face Finder` + the eight relation checkboxes, the four Reference
  modes), `settings` (Overflow Behavior: Automatic / Extend Change Face /
  Extend Incident Face / Extend Cap Face), `footer` (Preview / Show Result /
  OK / Apply / Cancel), `hud` (Motion Group face rules + the
  Chain Between / Tangent Angle Options window) and `dialog_options` (gear
  menu, favorites, Collapse Dialog, Reset, Help).  See
  [`docs/nx-make-coaxial-dialog.md`](docs/nx-make-coaxial-dialog.md).
- **Make Parallel dialog objects** - `op.open_make_parallel()` returns a
  `MakeParallelDialog` for the NX 2606 **Home > Synchronous Modeling > More >
  Relate > Make Parallel** command: `motion_face` (a planar face),
  `stationary_face` (a planar face or datum plane), `through_point` (the
  optional Specify Point row), `motion_group` (the seed motion face plus added
  faces), `results` / `face_finder` / `reference` for the Face Finder tabs
  (`Found` groups, `Use Face Finder` + the eight relation checkboxes, the four
  Reference modes), `settings` (Overflow Behavior), `footer` (Preview / Show
  Result / OK / Apply / Cancel), `hud` (Motion Group face rules + the Chain
  Between / Tangent Angle Options window) and `dialog_options` (gear menu,
  favorites, Collapse Dialog, Reset, Help).  See
  [`docs/nx-make-parallel-dialog.md`](docs/nx-make-parallel-dialog.md).
- **Fit Curve dialog objects** - `op.open_fit_curve()` returns a
  `FitCurveDialog` for the NX 2606 **Home > Curve > Advanced > More > Fit
  Curve** command: `type` (Fit Spline / Fit Line / Fit Circle / Fit Ellipse
  and Show Shortcuts), `target` (Source: Infer / Specified Points / Chained
  Points / Curve / Face / Facet Body, `Select Object (n)`, Edit Fit Points),
  `point_constraints` (Specify Constraints, End Constraints: Start / End,
  Specify Tangent, Reverse Direction), `projection` (XC / YC / ZC / Normal /
  View / Vector), `parameterization` (Method: Degree and Segments / Degree
  and Tolerance / Template Curve, Degree, Segments, Tolerance, Closed,
  Uniform Segments, Select Template Curve, Keep Template Curve Selected),
  `results` (Number of Poles, Number of Segments, Maximum Error, Average
  Error, Radius / Major Radius / Minor Radius, Reverse Direction), `extension`
  (Symmetric, Start / End None / By Value / By Point), `settings`
  (Associative, Automatic Point Rejection, Rejection Threshold),
  `fit_conditions` (Radius, Closed for Fit Circle / Fit Ellipse), `footer`
  (OK / Apply / Cancel) and `dialog_options` (gear menu, Reset, Help,
  Close).  See [`docs/nx-fit-curve-dialog.md`](docs/nx-fit-curve-dialog.md).

## Install

Python 3.9+ on Windows is required (3.12 is tested). The core package has no mandatory third-party dependencies. RapidOCR is an optional, recommended OCR backend:

```powershell
py -m pip install -e ".[rapid]"
nxoperator doctor
```

`rapid` installs `rapidocr` and its ONNX Runtime engine (`onnxruntime`). Without that extra, the Windows OCR fallback is used. The RapidOCR wheel in this environment bundles its default PP-OCRv6 models; use a proxy if your network needs one:

```powershell
py -m pip install rapidocr onnxruntime --proxy http://127.0.0.1:8080
```

Without installing, run it with `python -m nxoperator ...` from the repository root.

## Quick start

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter", record_dir="docs/steps", title="NX bearing housing")
op.focus()

op.click_text("Sketch")                    # OCR finds the ribbon label and clicks it
op.record("进入草图", "Create Sketch 对话框出现，选择 XY 平面")
op.click(1180, 650)                        # click the datum plane in the viewport
op.click(590, 631)                         # OK

op.invoke_search_command("Cylinder")       # real Ctrl+Space command search
op.record("圆柱对话框", "设置直径、高度与布尔操作")
```

Every recorded step produces a line in `timeline.json`, for example:

```json
{
  "n": 3,
  "label": "圆柱对话框",
  "note": "设置直径 72、高度 56、布尔合并",
  "image": "03-圆柱对话框.png",
  "window": "Designcenter Modeling"
}
```

Render it to Markdown:

```python
from nxoperator import render_markdown
render_markdown("docs/steps/timeline.json", "docs/steps/walkthrough.md",
                title="NX 建模操作记录")
```

or `nxoperator render docs/steps/timeline.json docs/steps/walkthrough.md`.

## Quick actions, shortcuts and interface capture

The recorded action/shortcut data comes from the NX 2606 UI screenshots in
this repository's NX workflow. Coordinates are window-relative for the
1832x1026 Designcenter layout; `list_actions()` is the quick way to see what is
already known.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")

op.list_actions()                 # recorded ribbon actions
op.list_actions("PMI")            # only the PMI tab
op.list_actions(query="Linear")   # free-text filter

op.list_actions()[1].to_dict()    # source, note, coordinates

op.switch_app("Modeling")         # clean Modeling mode (add-ons off)
op.switch_app("Assemblies")       # Modeling base + Assemblies add-on
op.switch_app("PMI")              # Modeling base + PMI add-on
op.switch_app("Assemblies", keep_addons=True)

op.click_action("PMI", "Linear")  # switch to PMI first if needed
op.click_action("PMI", "Linear", app="PMI")  # switch_app then click
```

`switch_app` is exclusive by default: switching to Modeling turns the
Assemblies/PMI add-ons off, and switching to one add-on turns the other off.
Use `keep_addons=True` to leave the other add-ons untouched. Base applications
use the recorded shortcuts (`Ctrl+M`, `Ctrl+Shift+M`, `Ctrl+Shift+D`); the
Assemblies and PMI checkboxes are read from a screenshot before they are
clicked.

Recorded shortcuts can be listed and invoked from the shortcut object:

```python
op.shortcuts.list()
op.shortcuts.list(scope="Application")
op.shortcuts.get("Modeling").chord     # "ctrl+m"
op.shortcuts("Modeling")               # sends Ctrl+M
op.shortcuts("Ctrl+Space")             # sends the Search shortcut
```

The visible NX 2606 shortcuts recorded here are Modeling (`Ctrl+M`), Sheet
Metal (`Ctrl+Shift+M`), Drafting (`Ctrl+Shift+D`) and the title-bar Search
(`Ctrl+Space`). Shortcuts that were not observed on the UI are not invented.

Capture an interface by its window title, or crop a window-relative region:

```python
op.capture_interface("tmp/linear-dialog.png", title="Linear Dimension")
op.capture_interface("tmp/ribbon.png", title="Designcenter Modeling",
                     region=(0, 30, 1500, 180))
```

## Searching NX commands

```python
results = op.search("Dimension")
for result in results:
    print(result.index, result.category or "-", result.name)

op.click_search_result("Linear Dimension")   # click by name or index
# or: op.search("Dimension", select="Linear Dimension")
op.chord("escape")                          # close the popup if it is still open
```

`search()` returns the rows under NX's `Suggested Commands` and
`Other Commands` headings; the headings themselves are not returned as
selectable results. It leaves the search popup open so a result can be
clicked. NX 2606's search popup uses no child HWNDs: `EnumChildWindows`
returns none and Windows UI Automation exposes no descendants. The popup
window is still identified through Win32 window enumeration, but its result
rows are read with OCR (RapidOCR when installed).

## CLI examples

```powershell
nxoperator windows
nxoperator --window Designcenter shot --out tmp/nx.png
nxoperator --window Designcenter key "ctrl+s"
nxoperator --window Designcenter click 543 805
nxoperator --window Designcenter search "Cylinder"
nxoperator --window Designcenter ocr --contains "Sketch"
nxoperator search "Dimension" --list
nxoperator measure tmp/extrude.png --axis rows --region 393,239,333,680
```

## UI-only rules

1. **No NXOpen, no journals, no import of a CAD API.** The operator only sees pixels and sends input. The shell path for this project was reviewed to keep `run_journal` / `NXOpen` out of the deliverable and the evidence.
2. **Use the real dialog.** Values are typed into the visible fields. Boolean modes are chosen from the dropdown; axis/point selectors are chosen in the UI.
3. **Screenshots are part of the record.** A step that is not visible is not claimed.
4. **Never hide a failed interaction.** `focus()` returns a verified foreground window; missing OCR text, missing popups and failed interactions raise instead of continuing silently.
5. **The human owns the modelling decision.** NXOperator clicks and types; it does not decide dimensions, dimensions/constraints, or whether a result is mechanically sound.

## Practical notes learned on Designcenter 2606

- **Send scan codes.** NX did not react to modifier chords until `MapVirtualKeyW(vk, 0)` was added to the `KEYBDINPUT` event. `chord("ctrl+s")`, `ctrl+f` (fit) and the Ctrl+Space search then worked.
- **NX edit fields do not honour Ctrl+A reliably.** Clear a field with `Home`, `Shift+End`, `Delete`; then type. Click the middle of the numeric input rather than the unit arrow on the right.
- **Double-clicking a numeric value selects it.** That is a quick way to replace `50` with `72` without a select-all chord.
- **Use Up/Down in a combo box.** Clicking a dropdown row can hit the neighbouring row by a few pixels; `click(); chord("up" / "down"); chord("enter")` is more reliable.
- **The command search has state.** Clear its previous text before typing a new command. `invoke_search_command()` does this with line-selection keys.
- **A Cylinder starts at Specify Point along +Z.** It is not "extruded up from the bottom face". NX opens new primitives with the point method **Inferred Point**, which follows the cursor/origin even if XC/YC/ZC are typed; switch the method to **Cursor Location** before entering explicit WCS coordinates. Use `op.set_wcs_point(0, 0, 16)` for a boss that must start on a 16 mm plate. The first version of the included walkthrough missed exactly this and made a Z=0..56 boss instead of Z=16..72.
- **Dialogs are sometimes embedded panels, not top-level windows.** NX's Cylinder and Extrude dialogs appear inside the main window. Look at the screenshot after opening a command instead of only waiting for a new HWND.
- **Dialog height changes while you fill it.** The Boolean and Settings sections can expand after a selection, moving OK. Compute the dialog rectangle again just before pressing OK instead of reusing the rectangle captured when the dialog opened.
- **OCR labels are not words.** Windows OCR returns `Boolea n`, `Earameters`, or leader glyphs mixed with `Diameter`. RapidOCR usually splits ribbon labels more cleanly (for example the NX 2606 PMI tabs are separate boxes), but still merges some neighbours such as `Rapid` / `Linear Radial`. Use `find_ocr_line` / `set_number_field` (whitespace-insensitive, substring by default) instead of an exact match on a raw OCR line. `OcrLine.score` is available for confidence filtering with the RapidOCR backend.
- **Point selection defaults to Inferred Point.** If a primitive needs an explicit X/Y/Z, switch the point dialog's method to a coordinate method before typing numbers; otherwise NX may keep using the inferred origin. For coaxial features, selecting the datum origin is exactly what this walkthrough uses.
- **Larger NX dialogs and tooltips can extend outside a cropped window screenshot.** Record with full-screen capture (`record(full_screen=True)`, the default) when the documentation should show the whole operation.
- **OCR is a locator, not a data source.** Windows OCR can merge adjacent ribbon labels into one line; RapidOCR is better but can still merge neighbours. Prefer coordinates from a screenshot for icon clicks and OCR for isolated labels or explicit verification.
- **DPI matters.** Call DPI awareness once at startup (done by the package) so OCR pixels, capture pixels and pointer coordinates are all physical pixels.

## Layout

```text
nxoperator/
  _win32.py       ctypes structures and Win32 prototypes
  window.py       window enumeration, focus, rectangles
  input.py        mouse / keyboard / clipboard
  capture.py      GDI screenshot
  png.py          dependency-free PNG encoder
  operator.py     NXOperator public API, OCR, recorder
  ocr_rapid.py    RapidOCR (Python/ONNX Runtime) backend, optional
  actions.py      recorded ribbon actions, application modes and shortcuts
  cli.py          command line entry point
  powershell/
    ocr.ps1       Windows OCR (WinRT)
docs/
  nx-bearing-housing.md   step-by-step NX UI walkthrough with images
  nx-brake-rotor.md       vented brake rotor, 11-feature UI walkthrough
  nx-flange-housing.md    flanged bearing housing with lifting lug, 15 features
  nx-bearing-cap.md       ribbed bearing end cap, 16-feature UI walkthrough
  steps/                  recorded screenshots
  steps-brake-rotor/      brake-rotor screenshots
  steps-flange-housing/   flange-housing screenshots
  steps-bearing-cap/      bearing-cap screenshots
tests/
```

## A real walkthrough is included

[docs/nx-bearing-housing.md](docs/nx-bearing-housing.md) contains the complete, screenshot-backed UI sequence used to build a flanged bearing housing in NX: new part, sketch and dimensions, extrude, boss cylinder, flange, upper step and final through bore. The matches are also implemented in the companion project `ai-cad` under `data/docs/bearing-arm.json`.

[docs/nx-brake-rotor.md](docs/nx-brake-rotor.md) is the second full walkthrough, a vented automotive brake rotor with a hat, an internal cavity, a central hub, ten vent holes and five bolt holes in two circular patterns. It records all 11 final features, the corrected Ø200 cavity, the Start-offset bolt-hole extrude that is copied by the pattern, and the AICad parity volume. The companion AICad document is `data/docs/brake-rotor.json`.

[docs/nx-flange-housing.md](docs/nx-flange-housing.md) is the third full walkthrough, a flanged bearing housing with a side lifting lug, an Ø80 through bore, an Ø100×20 bearing-seat counterbore, eight Ø18 bolt holes on R100 and a 16×6 keyway — 15 final features. It exercises a numerical **Rectangle** sketch (two WCS corners, no mouse-drawn geometry), a symmetric **Extrude** (Start −6 / End 6), a **Block** subtract and the Part Navigator's sketch-editing/remap flow. The companion AICad document is `data/docs/flange-housing-ui.json` and the parity evidence is `ai-cad/docs/evidence/nx-aicad-flange-housing.md`.

[docs/nx-bearing-cap.md](docs/nx-bearing-cap.md) is the fourth full walkthrough, a ribbed bearing end cap: an Ø200×16 flange, an Ø160 spigot, an Ø110 boss, two radial ribs built with **Block** Unite, an Ø62 through bore with an Ø80×18 counterbore, eight Ø10 bolt holes on R90 and an Ø10 oil hole — 16 final features. It records the Block `Select Body (1)` step needed for Unite and the NX 2606 Hole point flow (an embedded Sketch Point task whose point sketch is absorbed into the Hole). The companion AICad document is `data/docs/bearing-cap-ui.json` and the parity evidence is `ai-cad/docs/evidence/nx-aicad-bearing-cap.md`.

## Limits

- Windows only. Window capture, input and DPI are Win32 facilities; the default OCR is RapidOCR (optional, Python) and Windows OCR is the fallback.
- UI coordinates assume the documented desktop/window size; `ocr` and the window/command-search helpers help, but this is not a layout-independent UI automation framework.
- OCR quality varies with font size and language pack. RapidOCR uses its bundled Chinese/English PP-OCRv6 models; `language` and `scale` arguments apply to the Windows fallback.
- The operator does not repair geometry or substitute for NX's modelling decisions.
- In a primitive dialog, setting Boolean=Unite/Subtract/Intersect makes NX 2606 auto-select the only existing body in `Select Body (1)`. Do not click the viewport to "select the body" while `Specify Vector` or `Specify Point` is still the active prompt: that click redefines the axis/point instead. This was the cause of the eight misplaced bolt holes in ai-cad issue #181; verify the result in Top view after a hole pattern.
- **Block** is different: after Boolean=Unite the `Select Body` list can stay empty. Click the body button on the `Select Body` row (when the active prompt is Origin/Specify Point, a viewport click redefines the point instead) until `Select Body (1)` appears, then confirm. A Block created with Unite and no target becomes a separate body and can be hidden inside the base solid.

## License

MIT. See [LICENSE](LICENSE).

- **Expressions dialog objects** - `op.open_expressions()` returns an `ExpressionsDialog` for the NX 2606 **Tools > Expressions** window: `visibility` (Show / Expression Groups dropdowns, Show Locked Formula Expressions, Enable Advanced Filtering, the funnel **Filter** panel and the `Displaying N of M expressions` status), `actions` (New Expression, Create/Edit Interpart Expression, Create Multiple Interpart Expressions, Edit Multiple Interpart Expressions, Replace Expressions, Open Referenced Parts, Update for External Change), `table` (Name / Formula / Value / Units / Dimensionality / Type / Source; `names` / `count` / `select` / `add` / `edit_formula` / `edit_name` / `delete`), `import_export` (Import Expressions / Export Expressions), `settings` (Delay Expression Update, Display Only Pending Changes, Limit External Change to Work Part) and `footer` (OK / Apply / Cancel plus the `Cancel Expression Changes` Yes/No prompt). The window is parked off-screen to the right; `ensure_visible()` drags it left to expose the table. See [`docs/nx-expressions-dialog.md`](docs/nx-expressions-dialog.md).
- **Feature Expressions view objects** - `op.open_feature_expressions()` opens the Expressions window with `Show = Feature Expressions` (the view is a Show category, not a separate command): `exp.feature_expressions` exposes `activate` / `show_all` / `active`, `select_feature(name, ctrl=...)` via the Part Navigator (rail icon located by its tooltip), `select_in_graphics(x, y)` for a click on model geometry, `clear_selection`, `features`, `part_navigator_visible` / `open_part_navigator` / `close_part_navigator`, `displaying` / `count` / `names`, `edit_formula` / `edit_name` / `select_row`, `new_expression`, and `apply` / `ok` / `cancel`. Observed: no feature or a datum gives 0 rows; the last feature picked wins in a multi-selection; the table shows Name / Formula / Value / Units / Dimensionality / Type / Source with feature-qualified Source; Apply rebuilds the feature and returns Show to All Expressions; feature expressions cannot be deleted from this view. `visibility.show_type()` now picks the Show option from its popup window (works with the Part Navigator docked). See [`docs/nx-feature-expressions-dialog.md`](docs/nx-feature-expressions-dialog.md).
- **File > Export menu and dialog objects** - `op.open_export()` returns the NX 2606 File > Export flyout with its 24 `ExportFormat` commands (Part, Parasolid, User Defined Feature, Publish Technical Data Package, PDF, CGM, STL, 3MF, OBJ, IFC, Polygon File, Extended Reality, Author HTML, JT, VRML, Image, IGES, STEP, AutoCAD DXF/DWG, 2D Exchange, Heal Geometry, CATIA V4, CATIA V5, ACIS), and `op.open_export("step")` (or `menu.open(key)`) opens the matching dialog object: `tabs` (Files / Data to Export / Advanced and the JT, TDP and UDF pages), `export_from` (Displayed Part / Existing Part), `output` (the file path row with `value()` / `set(path)`), the format's option objects (STL `file_type` / `chordal_tolerance` / `angular_tolerance` / `file_header` / `triangle_display` / `review_errors`, STEP `application_protocol`, OBJ `units`, ACIS `version`, CATIA V5 check boxes, PARASOLID/Iges/TDP/TDP/Publish/PDF/CGM options and so on) and the wizard footer (`ok` / `apply` / `cancel` / `back` / `next` / `finish`). The flyout is taller than the screen; `ExportMenu.BOTTOM_ITEMS` holds the calibrated wheel-scrolled entries. See [`docs/nx-export-dialog.md`](docs/nx-export-dialog.md).

- **Helix dialog objects** - `op.open_helix()` returns the NX 2606 **Helix** dialog: `type` (Along Vector / Along Spine / Show Shortcuts), `spine` (Along Spine Select Curve row with its HUD), `orientation` (Inferred / Specified, the Specify CSYS row with the nested 19-type **CSYS** window and quick palette, Angle), `size` (Diameter / Radius, Law Type Constant / Linear / Cubic / linear and cubic along Spine / By Equation / By Law Curve with Start-End values, Select Spine, Values along Spine, Parameter / Function and Select Law Curve / Base Line / Reverse Direction), `pitch` (the same law model), `length` (Limits / Turns, Turns, Start / End Limit and the Along Spine Location combo: Arc Length / % Arc Length), `settings` (Turn Direction, Distance Tolerance, Angle Tolerance), `footer` (OK / Apply / Cancel), `dialog_options` (gear menu, Save Favorite As, Collapse Dialog, Reset, Help, title-bar undo, Close) and the numeric value menu. See [`docs/nx-helix-dialog.md`](docs/nx-helix-dialog.md).

- **Motion application / Motion Joint Wizard objects** - `op.open_motion()` switches to NX 2606 `Designcenter Motion` via Ctrl+Space `Motion`; `op.open_motion_new_simulation()` → `MotionNewSimulationDialog` (template `Simcenter 3D Motion`, name/folder/Part to Reference, OK/Cancel); `op.open_motion_environment()` → `MotionEnvironmentDialog` (Solver Option `Simcenter 3D Motion` / `Designcenter Motion`, `Component-based Simulation`, `Start Joint Wizard upon New Simulation`, OK/Cancel); `op.open_motion_joint_wizard()` → `MotionJointWizardDialog` (constraint rows `COMP_A->COMP_B |MAPP001 (Planar)`, `select_row`, `toggle_active_status` → `<inactive>`, `set_row_active`, OK/Cancel, auto move on-screen); `op.open_motion_grounding_prompt()` → `MotionGroundingPrompt` (`motion_body()`, `yes()` adds a fixed joint, `no()` leaves it ungrounded); `op.open_motion_body_dialog()` → `MotionBodyDialog` (`Select Object (n)`, Mass Properties Option, Name, `Fix the Motion Body without Joint`, OK/Cancel). Validated on a 4-component Distance-constraint fixture; see [`docs/nx-motion-simulation.md`](docs/nx-motion-simulation.md).


- **Divide Curve dialog objects** - op.open_divide_curve() returns a DivideCurveDialog for the NX 2606 **Divide Curve** command (Ctrl+Space -> Divide Curve): mode / set_mode across Equal Segments, By Bounding Objects, Arc Length Segments, At Knot Point and At Corners; shortcuts_shown() / 	oggle_show_shortcuts() for the five icon shortcut buttons; curve (Select Curve picker, answers the two Studio Spline creation-parameter prompts), segments (Segment Length Equal Parameter / Equal Arc Length, Number of Segments), rc (Arc Length, derived Number of Segments / Partial Length), knots (Method By Knot Number / Select Knot Point / All Knot Points, Knot Number, Select Point picker), corners (Method By Corner Number / Select Corner / All Corners, Corner Number, Select Point picker), ounding (Object: Existing Curve / Project Point / Line by 2 Points / Point and Vector / By Plane, Select Object, Specify Intersection, List), ooter (OK / Apply / Cancel) and 	itle_bar (Undo / Help / Close).  See [docs/nx-divide-curve-dialog.md](docs/nx-divide-curve-dialog.md).

- **N-Sided Surface dialog objects** - `op.open_nside_surface()` returns an `NsideDialog` for the NX 2606 **N-Sided Surface** command (Ctrl+Space -> `N-Sided Surface`; no ribbon button): `top` (`Trimmed` / `Triangular` + `Show Shortcuts`), `outer` (Outer Loop `Select Curve (n)` picker, closed loop required; an open chain raises `Invalid section string definition.`), `constraint_faces` (folded `Select Face (n)`; a picked hole wall enables Continuity and defaults it to `G1 (Tangent)`), `uv` (`Area` / `Spine` / `Vector`; `uv.interior` Interior Curves with `Select Curve`, `Specify Origin Curve`, `Add New Set`, `List`; `uv.rectangle` Define Rectangle with `Specify Point 1/2` + `Reset Rectangle`; Spine `Select Curve`; Vector `Specify Vector`), `shape` (`Continuity` G0 / G1 / G2, `Center Control` `Center Flat` numeric + `Reset Center Control`), `settings` (`Trim to Boundary` off by default -> preview trimmed to the loop, `Tolerance` G0 mm / G1 deg), `footer` (`Preview`, `Show Result`, `OK`/`Apply`/`Cancel`) and `dialog_options` (gear menu `N-Sided Surface (Less)/(More)`, favorites, collapse, reset, help). See [docs/nx-nside-surface-dialog.md](docs/nx-nside-surface-dialog.md).

- **CAM — Milling Tool-5 Parameters dialog objects** - `op.open_milling_tool()` returns a `MillingToolDialog` for the NX 2606 Manufacturing **Create Tool → Milling Tool-5 Parameters** flow. It exposes `tabs` (Tool / Shank / Holder / More), `dimensions` (D / R1 / B / A / L / FL / Flutes / RD / RL), `description`, `numbers`, `offsets`, `information`, `library`, `preview`, `shank.define`, `holder` (source Specify/Solid Body, LD/L/UD/B/R1, tool insertion OS, add/delete/move holder steps), `more` (Direction None/CLW/CCLW, Manual Tool Change, Coolant Through, Holder Number, Text, Tracking Points, Z Mount, Tool Color, Ramp Angle, Helical Diameter, Min Ramp Length, Max Cut Width and mm/%Tool Diameter units), `footer` (OK/Cancel) and the nested `TrackingPointsDialog` / `MillingToolColorDialog`. The NX 2606 session also created a milling setup/tool/operation and generated a **FACE_MILL_MIDPASS** toolpath on a block's top face. See [`docs/nx-milling-tool-dialog.md`](docs/nx-milling-tool-dialog.md).
