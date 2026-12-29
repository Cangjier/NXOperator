# NX 2606 Reflection Analysis dialog objects

`op.open_reflection_analysis()` returns a `ReflectionAnalysisDialog` for the
NX 2606 **Analysis → Face Shape → Reflection** command (window title
`Reflection Analysis`, a 322 px wide top-level dialog at the right edge).

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
ra = op.open_reflection_analysis()
ra.target.select_at(760, 450)            # pick a face / facet body in the viewport
ra.image.select_pattern("Black and White Lines")
ra.image.set_number_of_lines(16)
ra.image.set_line_orientation("Vertical")
ra.image.set_line_thickness("Thick")    # Black Lines only
ra.image_orientation.move_horizontal()
ra.image_orientation.slide_to(0.7)
ra.settings.expand()
ra.settings.set_reflectivity(80)
ra.settings.set_image_size("Reduce Scale")
ra.settings.set_display_resolution("Fine")
ra.settings.set_show_facet_edges(True)
ra.footer.apply()                        # creates the analysis object, dialog stays
ra.footer.cancel()
```

All methods use real UI input (viewports clicks, dropdown menus, sliders and
OCR); no NX SDK is used.

## Top-level objects

| Attribute | Type | Purpose |
|---|---|---|
| `type` | `ReflectionType` | Type list: Line Images / Scene Images / Image From File; `show_shortcuts()` |
| `target` | `ReflectionTarget` | `Select Face or Facet Body (n)`, `count()`, `select_at(x, y)` |
| `image` | `ReflectionImage` | line patterns, Number of Lines, Line Orientation, Line Thickness, scenes, image file |
| `image_orientation` | `ReflectionImageOrientation` | Move Horizontal / Move Vertical / Rotate, `slide_to(fraction)` |
| `face_normals` | `ReflectionFaceNormals` | Reverse Face Normal, Specify Interior Position, Restore All Face Normals |
| `settings` | `ReflectionSettings` | Face Reflectivity, Image Size, Display Resolution, Show Facet Edges |
| `footer` | `ReflectionAnalysisFooter` | OK / Apply / Cancel |
| `dialog_options` | `ReflectionDialogOptions` | gear menu, Reset, Save Favorite (As...), Collapse Dialog, Help |
| `groups` | dict | `Target`, `Image`, `Image Orientation`, `Face Normals`, `Settings` group objects |

## Option lists observed on NX 2606

```python
REFLECTION_ANALYSIS_TYPES      = ("Line Images", "Scene Images", "Image From File")
REFLECTION_LINE_PATTERNS       = ("Black Lines", "Black and White Lines", "Colored Lines")
REFLECTION_LINE_COUNTS         = (1, 2, 4, 8, 16, 32, 64, 128, 256)
REFLECTION_LINE_ORIENTATIONS   = ("Horizontal", "Vertical", "Both")
REFLECTION_LINE_THICKNESSES    = ("Thin", "Normal", "Thick")
REFLECTION_IMAGE_SIZES         = ("Keep Current", "Reduce Scale")
REFLECTION_DISPLAY_RESOLUTIONS = ("Coarse", "Standard", "Fine", "Extra Fine",
                                  "Super Fine", "Ultra Fine", "User Defined")
```

NX 2606's Line Orientation menu on the calibrated machine exposes Horizontal
and Vertical (the documented Both item is not shown in this build).  The
module still accepts Both so a build that exposes it works unchanged.

## Notes

- Number of Lines is set by choosing from its real dropdown.  Typing a value
  and pressing Enter would also activate NX's dialog default (OK), so
  `set_number_of_lines()` deliberately uses the list.
- `image.pattern()` infers the current pattern from the controls that remain
  visible: Line Thickness means Black Lines, "Number of Colored Lines" means
  Colored Lines, and a Black and White Lines combo means the black/white
  pattern.
- `image.select_scene(index)` uses the 4 x 3 scene grid (0..11, row-major).
- `image_orientation.slide_to(fraction)` locates the teal slider thumb in a
  screenshot and drags it; 0 = left end, 1 = right end.
- `settings.set_reflectivity(percent)` clicks the Face Reflectivity track.
- `show_shortcuts()` replaces the Type list with three shortcut icons; the
  next `type.set(...)` chooses one of those icons.
- The group fold triangles are at the left inset of the dialog
  (`window.rect.x + 17`), not on the group title text.
- `dialog_options.open_menu()` returns the real gear menu
  (`Reflection Analysis (Less)/(More)`, `Dialog Options`, `Hide Collapsed
  Groups`, `Show Collapsed Groups`, `Save Favorite`, `Save Favorite As...`,
  `Collapse Dialog`, `Reset`, `Help`).

See the work-3 NX operation manual for screenshots of every control.
