# NX 2606 Show and Hide dialog objects

`nxoperator.showhide` wraps the NX 2606 **View → Content → Show and Hide**
dialog as objects.  It drives the real UI (OCR + mouse + keyboard) and never
imports an NX SDK.

This document was produced by the work-3 Show and Hide manual round on
2026-12-25 (English UI, 1832×1026 desktop, NX 2606).  The documentation
fixture is a nut part with a solid body, a sketch, a datum coordinate system
and PMI dimensions.

## Command entry

| Item | Observed on NX 2606 |
| --- | --- |
| Ribbon | `View` tab → `Content` group → `Show and Hide` |
| Dialog | `Show and Hide`, docked on the right, 362 px wide and about 422 px tall (x=1493 in the clean run; x=1470 after collapse/expand) |
| Title bar | gear (dialog options), Help `?`, collapse/close controls |
| Footer | `Close` (no OK / Apply / Cancel) |
| Prompt | `Choose Show or Hide on an object.` |

The command is also available from the classic menu (`View → Show and
Hide`).  The ribbon label OCRs as two lines, `Show` and `and Hide`; the icon
is above the second line.

## Dialog contents

The dialog is a tree of object types.  Every row has a `Show` button (eye)
and a `Hide` button (slashed eye) in the two right-hand columns.

Fixture rows observed (a document only lists the types it contains):

```text
All
Geometry
  Bodies
    Solid Bodies
  Sketches
  Datums
    Coordinate Systems
PMI Objects
  PMI Dimensions
```

* Clicking **Hide** on a row hides every object of that type; the viewport
  updates immediately.  The main-window status bar reports
  `N objects hidden`.
* Clicking **Show** on a row shows every object of that type; the status bar
  reports `N objects shown` (for the fixture, `Show All` reported
  `19 objects shown`).
* The **All** row shows or hides every supported type in one click.
* Nodes with a `+` / `−` marker can be expanded / collapsed (`PMI Objects` →
  `PMI Dimensions`); leaf rows have no marker.
* Hovering a Show/Hide button shows a tooltip such as `Hide Solid Bodies` or
  `Show All`.
* The title-bar gear menu contains `Collapse Dialog` and `Help (F1)`.
  A collapsed dialog is a title-bar-only window; double-clicking that title
  bar expands it again.  The bottom `Close` button closes the dialog.
* The dialog does not create a feature and has no commit step: each Show /
  Hide click is applied at once.  Visibility changes are not an undo step.

## Python usage

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
view = op.open_show_and_hide()        # returns ShowHideDialog

print(view.names())                   # ['All', 'Geometry', ...]
view.hide("Solid Bodies")             # hide every solid body
view.status()                         # e.g. '1 objects hidden'
view.show("Solid Bodies")

view.hide_all()                       # the All row's Hide button
view.show_all()                       # the All row's Show button

view.expand("PMI Objects")            # tree node with a + marker
view.hide("PMI Dimensions")
view.show("PMI Dimensions")
view.collapse("PMI Objects")

view.dialog_options.collapse()        # gear → Collapse Dialog
view.expand_dialog()                  # double-click the collapsed title bar
view.close()                          # the bottom Close button
```

Rows are addressed by their visible name (whitespace and case are ignored;
OCR decoration such as `[] All` is stripped).  The dialog is re-read with OCR
on every call, so a left/right dock or a moved dialog still works.

## Implementation notes

* The dialog rectangle is always found by the window title `Show and Hide`;
  the collapsed state is a 24 px tall window with the same title.
* Show/Hide icon columns are derived from the `Show` / `Hide` header OCR
  centres (minus 10 px), with right-edge offsets as a fallback.  The icon
  centres stay usable after the dialog is moved.
* `rows()` expands a collapsed dialog, moves the pointer away to clear
  tooltips, filters the `Show` / `Hide` headers, `±` markers, `∅` icons and
  `N objects hidden/shown` status lines, and ignores tooltip duplicates
  (`Hide Solid Bodies` next to the `Solid Bodies` row).
* RapidOCR occasionally drops a highlighted tree row (observed for
  `Sketches` in one NX session).  `row()` retries the lookup with the Windows
  OCR engine through the per-call `op.ocr(ocr_engine="windows")` override, so
  the row name is still found.
* Tree expansion uses the `+` / `−` marker OCR line immediately left of the
  row, not a hard-coded x coordinate.
* `status()` reads the main-window bottom status line containing
  `objects hidden` or `objects shown`.

## Offline tests

`tests/test_showhide.py` drives the object API against a state machine that
reproduces the title, headers, type tree, Show/Hide columns, marker clicks,
collapse/expand and Close.  It covers reusing an open dialog, opening from the
View ribbon, per-type and All show/hide, PMI node expansion, a collapsed
dialog and the Windows OCR fallback for a row RapidOCR misses.
