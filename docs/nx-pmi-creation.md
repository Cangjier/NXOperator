# NX 2606 PMI 创建与模型视图绑定（nx-must #1044）

`nxoperator.pmi_creation` wraps the NX 2606 UI around **PMI display instances and
model views**.  NX creates a semantic PMI object plus a display instance that is
added to the **work view** only (unless the PMI preference *Display in all Views*
is set).  The MBD Navigator's `PMI` folder lists the display instances of the
active work view; switching the work view switches the listed PMI.

## Observed NX 2606 UI (1832x1026)

- **PMI tab**: Dimension (Rapid / Linear / Radial), Annotation (Note / Feature
  Control Frame / Datum Feature Symbol / Surface Finish / Edge Condition /
  Datum Target / Weld Symbol / Balloon), Table, Supplemental Geometry, Tools
  (Section View / Compare / Context), Display (Resize / Position / Edit
  Settings), TDP, Rule, Query, Advice.
- **MBD Navigator**: `Model Views` (standard 8 views + user views; the work view
  row is `(Work, Displayed)`), `PMI` (current work view's display instances by
  type).  `Add View` creates `<current>#1` under `User Defined` and makes it the
  work view; the new view starts without PMI.
- **PMI item context menu**: Hide, Settings..., Edit Appended Text..., Edit...,
  Display > (in Views..., in all Views), Navigate to Model View > (owning
  views), Suppress..., Edit Annotation Pane..., Copy, Delete, Rename,
  Properties, Move To (folder organisation, *not* view binding).
- **View row context menu**: Save, Create Section View, Resize PMI In View,
  Reset Orientation, Copy, Properties.
- **PMI Context** dialog: Identification (Name), Reference (Select PMI,
  Select Model View), Configuration; OK / Apply / Cancel.

## Objects

```python
from nxoperator import (
    NXOperator, PmiRibbon, PmiSession, PmiItem, PmiContextDialog, open_pmi_context,
)

op = NXOperator("Designcenter Modeling")
ribbon = PmiRibbon(op).activate()
session = PmiSession(op).activate()     # opens MBD Navigator + PMI tab
session.work_view()                     # "Trimetric"
session.activate_view("Front")          # double-click the view row
session.add_view()                      # Model Views > Add View
items = session.items()                 # display instances of the work view
angular = session.item("Angular")
angular.context_menu()                  # menu entries present
angular.display_actions()               # ("in Views...", "in all Views")
angular.navigate_to_model_view()        # ["Trimetric"]
angular.display_in_all_views()
angular.display_in_views(["Front"])
angular.hide(); angular.suppress(); angular.properties()

dlg = open_pmi_context(op)              # PMI > Tools > Context
dlg.state()["name"], dlg.state()["counts"]
dlg.set_name("Inspection")
dlg.pick_model_views(["Trimetric"])
dlg.ok()
```

Pure UI: OCR + pointer/keyboard, no NX SDK.  `tests/test_pmi_creation.py`
covers the catalogs/parsers and the active-view item lookup offline.

## Notes

- `PmiItem.navigate_to_model_view()` reads the submenu (e.g. `Trimetric (Work)`).
- `display_in_views()` picks views in the MBD Navigator, then clicks the
  command bar's OK.
- Menu/OCR timing on the NX 2606 desktop is slow; the wrapper waits 1.2-2.0 s
  per menu step.
- `Move To` only organises PMI into folders; it is not a view operation.

Captured manual: `nx-pmi-creation-manual.zip` on the ai-cad release tag `nx`
(work-3, 2026-12-30).
