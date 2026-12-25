# NX 2606 Text dialog (Modeling -> Curve -> Text)

`op.open_text()` (or `op.invoke_search_command("Text")`) opens the **Text**
command.  The command opens a 322 px wide docked window titled `Text` on the
right edge of a 1832x1026 desktop and exposes the whole dialog as objects.

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
text = op.open_text()

# Placement type: Planar / On Curve / On Face
text.type.mode()                     # 'Planar'
text.type.set_mode("On Curve")
text.type.toggle_shortcuts()

# Text Properties group
text.properties.expand()             # collapse/expand the group header
text.properties.text.set("NX 2026")
text.properties.font.choose_mode("Arial Black")
text.properties.script.choose_mode("Cyrillic")
text.properties.font_style.choose_mode("Bold")
text.properties.reference_text.set_checked(True)
text.properties.use_kerning_spaces.set_checked(False)
text.properties.character_spacing.expand()
text.properties.character_spacing.font_gap_factor.set_checked(True)
text.properties.character_spacing.font_gap_factor_value.set(0.5)
text.properties.character_spacing.collapse()

# Text Frame (Planar)
text.frame.anchor_location.choose_mode("Top Left")
text.frame.specify_point.set(0, 0, 0)            # Point dialog, WCS
text.frame.specify_point.point_dialog()          # the Point window
text.frame.specify_csys.activate()               # in-graphic CSYS pick
text.frame.specify_csys.csys_dialog()            # the CSYS window
text.frame.specify_csys.quick_palette()          # icon-only quick palette
# On Curve / On Face use % Parameter instead of Anchor Placement:
text.frame.set_anchor_location("Right")
text.frame.percent_parameter.set(30)
text.frame.reverse_character_direction.set_checked(True)

# Dimensions group
text.dimensions.expand()
text.dimensions.height.set(25)
text.dimensions.w_scale.set(120)
text.dimensions.lock_aspect_ratio.set_checked(True)
text.dimensions.shear.set(5)
text.dimensions.values()

# Print Mark Settings group
text.print_mark.expand()
text.print_mark.create_print_mark.set_checked(True)

# Settings group
text.settings.expand()
text.settings.associative.set_checked(True)
text.settings.join_curves.set_checked(True)
text.settings.create_bounding_box_curves.set_checked(True)

# On Curve placement rows
text.on_curve.curve.select_at(1038, 588)         # click a curve/edge
text.on_curve.set_orientation("Vector")         # Natural / Vector

# On Face placement rows
text.on_face.face.select_at(941, 545)
text.on_face.set_method("Section Plane")        # Curves on Faces / Section Plane
text.on_face.curve.select_at(1038, 588)

# Footer and gear menu
text.footer.apply()                  # keeps the dialog open
text.footer.ok()                     # closes the dialog
text.footer.cancel()
menu = text.dialog_options.open_menu()           # Text (Less)/(More), ...
text.dialog_options.collapse()
text.dialog_options.expand()
text.dialog_options.reset()
text.dialog_options.help()
text.close()
text.save_favorite_as()
```

## Dialog map (NX 2606, 1832x1026)

| Group | Objects and fields |
| --- | --- |
| Type | `Text (Less)` / `Text (More)` in the gear menu; top dropdown `Planar` / `On Curve` / `On Face` / `Show Shortcuts` |
| Text Properties | `Text` (multi-line entry), `Reference Text`, `Font` (long Arial/Bahnschrift/BIZ list), `Script` (Western, Baltic, Central European, Greek, Cyrillic, Turkish, Vietnamese, Arabic, Hebrew), `Font Style` (Regular, Italic, Bold, Bold Italic), `Use Kerning Spaces`, `Character Spacing` group (`Font Gap Factor` + value, `At Caret Position` + slider) |
| Text Frame | `Anchor Location` (Planar: 9 positions; On Curve / On Face: Center, Right, Left), `Anchor Placement`: `Specify Point (n)` (Point dialog 15 methods) and `Specify CSYS` (CSYS dialog 19 types + icon quick palette), `% Parameter`, `Reverse Character Direction` |
| Dimensions | `Length` (read-only), `Height`, `W Scale`, `Lock Aspect Ratio`, `Shear` |
| Print Mark Settings | `Create Print Mark` |
| Settings | `Associative`, `Join Curves`, `Create Bounding Box Curves` |
| On Curve | `Text Placement Curve` -> `Select Curve (n)`, `Vertical Orientation` -> `Orientation Method` (Natural / Vector) |
| On Face | `Text Placement Face` -> `Select Face (n)`, `Location on Face` -> `Placement Method` (Curves on Faces / Section Plane), `Select Curve (n)` |
| Footer | `OK`, `Apply`, `Cancel` |
| Title bar | gear menu (`Text (Less)`, `Text (More)`, `Hide/Show Collapsed Groups`, `Save Favorite`, `Save Favorite As...`, `Collapse Dialog`, `Reset`, `Help (F1)`), Help, Close |

`Text` entry notes: the field accepts real typing (`type_text`); the clipboard
paste path may close the command on this build, so `TextField.set()` types the
text instead.  The field row is located from the fixed `Reference Text` row
26 px below it because the OCR line of the box shows its content, not a label.

## Verification

The command was verified live on Siemens Designcenter / NX 2606:

* all three placement types switched through the real dropdown;
* `Planar`: Font / Script / Font Style menus, Reference Text, Use Kerning
  Spaces, Character Spacing, Anchor Location (9), Point dialog, CSYS dialog
  (19 types), Dimensions, Print Mark, Settings, Apply / OK / Cancel, gear
  menu, collapse / expand, Reset, empty-text validation;
* `On Curve` and `On Face`: curve / face picks on a block edge and face,
  Orientation Method (Natural / Vector), Placement Method (Curves on Faces /
  Section Plane), Anchor Location (Center / Right / Left), % Parameter,
  Reverse Character Direction, OK results;
* the part was saved with a block (80 x 60 x 20) plus planar, on-curve and
  on-face text.

See `tests/test_text.py` for the offline object tests.
