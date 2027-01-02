# NX 2606 CAM — CAM Machining Operation Properties

Entry: Manufacturing application, select a generated operation in the Operation Navigator, then **Home → Actions → Properties**. The command is enabled only for a selected operation. A small **CAM Machining Operation Properties** dialog (700×911 at x=730 on the reference desktop) opens; it only exposes OCR, pointer and keyboard driven objects in `nxoperator.operation_properties`.

```python
from nxoperator import NXOperator, open_operation_properties

op = NXOperator("Designcenter")
props = open_operation_properties(op, row=(185, 342), timeout=70)
print(props.attributes.name())                 # FACE_MILL_MIDPASS
print([r.title for r in props.traditional.attributes()])
props.traditional.add_attribute("WORK3_REVIEW_NOTE", "manual demo")
props.traditional.edit_value("WORK3_REVIEW_NOTE", "edited")
props.traditional.delete("WORK3_REVIEW_NOTE")
props.apply(); props.ok()
```

## Observable layout (English UI)

| Area | Controls |
| --- | --- |
| Title bar | `?` Help (opens NX documentation), `X` Close; `Esc` also closes (unapplied edits are discarded) |
| Tabs | **Attributes** (fresh open) and **General** (remembered on later opens) |
| Attributes → Context | **Interaction Method**: `Traditional` (default) or `Bulk Edit` |
| Attributes → CAM Machining Operation Attributes | Filter radios `All`, `Required`, `Unset`; `Managed Only` check box |
| Traditional table | `Title/Alias`, `Value`, `Units`, `T`…, `Type`, `R`…, `I`…; category rows `<No Category>`, `NX$CAM_TEMPLATE`; `GENERATED ON` and `CAM_PICTURE`, `CAM_TEXT`, `CAM_TOOLTIP` on the fixture |
| Traditional toolbar | Icon buttons: New, Cut, Copy, Paste, Delete |
| Traditional form | `Category (optional)`, `Title/Alias`, `Data Type` (`Null`, `Boolean`, `Integer`, `Number`, `String`, `Date`), radios `Value` / `Expression Formula`, `Value`, check button `Add New Attribute` / `Accept Edit`; `Allow Multiple Values` above the form |
| Export group | Collapsed `Export` expands to `Export Attributes to Information Window`; opens the NX **Information** listing (Set / Unset attributes by category) |
| Bulk Edit | Dialog shrinks to 649×703; `Table Display`: `Attributes in Columns` / `Attributes in Rows`; toolbar icons: New Attribute, Expression Formula, Clear Contents, Export to Spreadsheet |
| General | `Name` edit box, `Information` section (information icon only) |
| Footer | `OK`, `Apply`, `Cancel` |

## Operations verified live on the fixture

- Open dialog from the Properties ribbon icon; parse rows, categories, values and types.
- `All` → four attributes; `Required`, `Unset` and `Managed Only` → empty on the FACE_MILL_MIDPASS template.
- Sort by `Title/Alias` toggles ascending/descending.
- Empty-table context menu: `Export to Browser`, `Export to Spreadsheet`, `Expand All`, `Collapse All`, `Paste`.
- Row/cell context menu: `Cut`, `Copy`, `Delete`.
- Add plain custom attribute, select it, edit value with `Accept Edit`, Apply → dialog stays open; OK → closes; reopen shows the value persisted.
- Delete custom attribute (including one converted to an expression formula through Bulk Edit), Apply/OK removes it.
- Switch `Interaction Method` to `Bulk Edit`, choose `Attributes in Rows`; rows show `<No Category>` / `GENERATED ON` / custom attribute / `NX$CAM_TEMPLATE` / three template attributes.
- Double-click a Bulk Edit value cell, type and press Enter; value updates. `Expression Formula` opens a small dialog; applying a string literal such as `"formula result"` changes the cell and marks the row with an expression indicator.
- `Export Attributes to Information Window` opens the `Information` window with `Set Attributes` and `Unset Attributes` sections; Alt+F4 closes it.
- `General`: read `FACE_MILL_MIDPASS`, rename to `FACE_MILL_WORK3`, read back, restore. The Operation Navigator **Title** column is the title/alias, so a Name change may not alter the displayed title.
- `Allow Multiple Values` is clickable; `Data Type` list has six entries; `Category` list shows `NX$CAM_TEMPLATE`.

## Notes and OCR limitations

- `op.ocr` may truncate long values (e.g. `Designcenter 260...`), read the leading expression mark as `-` before a name, or misread the first category label. Parsing is best-effort and tolerant of those forms.
- Apply may take a moment; the helper waits and OK may need a second click if NX is still busy after Apply.
- `Clear Contents` is defined to skip required, read-only and inherited values; on the fixture's formula-backed cell no visible change was observed.
- The fixture was never saved; in-memory edits were discarded when NX was exited without saving.
