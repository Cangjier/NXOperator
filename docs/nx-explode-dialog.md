# NX 2606 Explosions panel, Edit Explosion dialog and Tracelines

The exploded-view commands are on the **Assemblies** ribbon tab, **Explosions**
group. The big **Explosions** button opens the docked **Explosions** panel; the
**Sequence** button is a separate command.

## Explosions panel

The panel lists the assembly's explosions in three columns: **Name**,
**Used in Views** and **Work** (a green check marks the work explosion). Below
the list is a row of eight icon buttons. Tooltips verified on NX 2606:

| # | Action | Tooltip |
|---|--------|---------|
| 1 | New Explosion | Creates a new explosion and uses it in the work view. |
| 2 | Copy to New Explosion | Copies explosion into a new explosion and uses the new explosion in the work view. |
| 3 | Edit Explosion | Repositions selected components in the current explosion manually or automatically. |
| 4 | Create Traceline | Create Traceline in the Work View Explosion |
| 5 | Show Explosion in Work View | Shows the assembly explosion in the work view. |
| 6 | Hide Explosion in Visible View | Hides the assembly explosion in visible view(s). |
| 7 | Delete Explosion | Deletes the selected explosions |
| 8 | Information | Lists information about an assembly explosion. |

Right-clicking an explosion row opens: **Copy Explosion**, **Rename Explosion**,
**Edit Explosion**, **Create Traceline**, **Hide Explosion**, **Delete Explosion**
and **Information**. **Rename Explosion** turns the Name cell into an inline edit
field (type the new name and press Enter). The panel's **Close** button closes
the panel.

**New Explosion**, **Copy to New Explosion** and **Edit Explosion** open the
**Edit Explosion** dialog; **Create Traceline** opens the **Tracelines** dialog;
**Information** opens an **Information** listing window.

## Edit Explosion dialog

```
Components to Explode
  Select Component (n)      viewport picking; the row shows the count
  Move Components           section header
    Explosion Type          Manual | Automatic
    -- Manual --
    Specify Orientation     shows the positioning tool (drag handles / direct entry)
    Move Handles Only       checkbox
    -- Automatic --
    Auto-explode All / Auto-explode Selected   icon button
  Edit Explosion State
    Unexplode Selected      moves selected components back to their unexploded positions
    Unexplode All           moves all exploded components back
    Original Position       available when the unexploded position differs from the original
  Settings
    Explosion Name          inline text field
    Auto-explode
      Use Additional Directions   checkbox
  OK   Apply   Cancel
```

The **Move Components** position of the menu depends on the explosion type:
Manual shows **Specify Orientation** and **Move Handles Only**; Automatic shows
**Auto-explode All** (or **Auto-explode Selected** once a component is picked).
**Unexplode Selected**, **Unexplode All** and **Original Position** act on the
selected components / the whole explosion; **Apply** keeps the dialog open,
**OK** closes it and **Cancel** discards the pending edit.

"``Move Components``" is the section header, not a button: clicking it collapses
or expands the section. Likewise **Settings** is a collapsible group.

Manual explosion on a picked component: activate `Select Component`, pick the
component in the viewport, set **Explosion Type = Manual**, click **Specify
Orientation** to show the positioning tool (the status bar shows *Drag a handle
or select a handle for direct entry*; the coordinate entry X/Y/Z appears next to
the tool), drag the tool's origin handle, then **Apply** / **OK**.

Automatic explosion: pick the components, set **Explosion Type = Automatic**
and click the **Auto-explode All** / **Auto-explode Selected** icon. With no
picked component the button is **Auto-explode All**.

## Tracelines dialog

**Create Traceline** opens **Tracelines** with **Start** (Specify Point, Start
Direction), **End** (End Object = Point, Specify Point, End Direction) and
**Path** (Alternate Solution), plus OK / Apply / Cancel. **Start Direction** and
**End Direction** are collapsible groups.

## API

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
panel = op.open_explosions()            # Assemblies > Explosions, if needed
panel.rows()                            # ['Explosion 1', ...]
panel.work_explosion()                  # row with the green Work check
panel.select("Explosion 1")
panel.context_menu("Explosion 1")       # row context menu
panel.rename("Explosion 1", "Demo")
dlg = panel.edit_explosion("Explosion 1")
dlg.component_count()
dlg.select_component_row(); dlg.pick_component(950, 550)
dlg.explosion_type()                    # 'Manual' / 'Automatic'
dlg.set_explosion_type("Automatic")
dlg.auto_explode_selected()
dlg.unexpload_all()
dlg.explosion_name(); dlg.set_explosion_name("Demo")
dlg.use_additional_directions(); dlg.set_use_additional_directions(True)
dlg.apply(); dlg.ok()
trace = panel.create_traceline("Demo")
trace.end_object(); trace.cancel()
info = panel.information("Demo"); info.text(); info.close()
panel.hide_in_visible_view("Demo")
panel.show_in_work_view("Demo")
panel.delete_explosion("Demo")
```

`op.open_edit_explosion()` reuses an open dialog, otherwise opens the panel and
creates a new explosion; `op.open_edit_explosion("Name")` edits that row.

Calibration notes: the panel window is 362 px wide at the top-right of the
1832x1026 screen; the icon row is at `y = 275` and the icon centres are at
`x = 30, 64, 98, 132, 166, 200, 234, 268` relative to the panel. The Edit
Explosion dialog is 322 px wide and **OK / Apply / Cancel** sit at its bottom;
the icon buttons (`Auto-explode ...`, `Unexplode ...`, `Original Position`) are
clicked at the right edge of their row. The **Name** column is only about 110 px
wide, so long explosion names are displayed truncated with `...`; the row
matcher accepts both the full name and the truncated prefix.
