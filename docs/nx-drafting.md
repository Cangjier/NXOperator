# NX 2606 Drafting（工程图）对象

`nxoperator.drafting` 把 NX 2606 工程图模块的三个 UI 组件封装为对象，供
`NXOperator` 通过真实界面操作调用（OCR + 鼠标/键盘，不使用 NXOpen）：

1. **创建工程图**：切换到 Drafting 时弹出的 **Sheet** 对话框（New Sheet / Edit Sheet）。
2. **工程图导航器**：Drafting 下的 **Part Navigator**，根节点为 `Drawing`。
3. **Home 选项卡**：Sheet / View / Dimension / Annotation / Table / Display 六组命令与它们的对话框。

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
op.switch_app("Drafting")                    # 无图纸时会弹出 Sheet 对话框
sheet = op.open_sheet_dialog()               # 或 op.open_new_sheet() / op.open_edit_sheet()
sheet.size_mode.set_mode("Standard Size")    # Use Template / Standard Size / Custom Size
sheet.set_size("A3")                         # A4 / A3 / A2 / A1 / A0
sheet.set_scale("1:1")                       # 20:1 … 1:100
sheet.set_sheet_name("Sheet 1")
sheet.set_sheet_number(1)
sheet.set_revision("A")
sheet.settings.expand()
sheet.units.set_mode("Millimeters")          # Millimeters / Inches
sheet.projection.set_mode("3rd Angle Projection")
sheet.ok()                                   # 或 apply() / cancel()

nav = op.drawing_navigator()
nav.rows()                                   # ['Drawing', 'Sheet "Sheet 1" (W...', 'Imported "Top...']
nav.sheets()
nav.views()
nav.select("Drawing")
nav.context_menu("Imported")                 # Settings..., Edit..., Add Projected View..., ...
nav.context_action("Sheet", "Edit Sheet...")

base = op.open_base_view()
base.set_model_view("Isometric")             # Top/Front/Right/Back/Bottom/Left/Isometric/Trimetric
base.set_scale("1:2")
base.settings.expand()
base.non_sectioned.set_checked(False)
base.place_at(700, 500)                      # 在图纸上点击放置
base.close()

projected = op.open_projected_view()
projected.place_at(1000, 560)
projected.close()

update = op.open_update_views()
update.show_all_views.set_checked(True)
update.cancel()

dim = op.open_drafting_command("Rapid Dimension")
dim.controls()
dim.close()
```

## 1. Sheet / Create Drawing

NX 2606 在**没有图纸的零件**切到 Drafting 时直接打开停靠的 `Sheet` 对话框；
`New Sheet` / `Edit Sheet` 打开的是同一个对话框（New Sheet 在 Edit 模式下窗口更宽，
且 Settings 只含 Units / Projection）。对象：

| 对象 | 说明 |
| --- | --- |
| `size_mode` | 单选：`Use Template` / `Standard Size` / `Custom Size` |
| `size()` / `set_size(name)` | 标准尺寸组合（`A4 - 210 x 297` … `A0 - 841 x 1189`） |
| `scale()` / `set_scale(value)` | `20:1, 50:1, 10:1, 5:1, 2:1, 1:1, 1:2, 1:5, 1:10, 1:20, 1:50, 1:100` |
| `templates()` / `select_template(name)` | Use Template 列表（A0 … A3） |
| `height` / `length` | Custom Size 的 Height / Length 数值 |
| `sheet_name()` / `set_sheet_name(name)` | Drawing Sheet Name（输入框在标签下一行） |
| `sheets_in_drawing()` | Sheets in Drawing 列表 |
| `sheet_number` / `revision` | Sheet Number、Revision |
| `settings.expand()` / `collapse()` | Settings 折叠组 |
| `units` | `Millimeters` / `Inches` |
| `projection` | `1st Angle Projection` / `3rd Angle Projection` |
| `always_start_view_creation` | 首次创建图纸时的复选框（Always Start View Creation） |
| `view_start` | `View Creation Wizard` / `Base View Command`（首次创建图纸时） |
| `ok()` / `apply()` / `cancel()` | 底部按钮 |

实测（NX 2606）：在 New Sheet 对话框里设置 A4、1:2、Use Template 列表、
Units → Inches、Projection → 1st Angle Projection 后均能读回；Custom Size 的
Height/Length 可读写。注意 New Sheet / Edit Sheet 的 Settings 不含
`Always Start View Creation`，该三项只在首次 Create Drawing 的 Sheet 对话框出现。

## 2. Drawing Navigator

Drafting 下的 Part Navigator 树（列 Name / C. / U.）：

```
Drawing
└─ Sheet "Sheet 1" (Work...)
   ├─ Imported "Top@1"
   └─ Out of Date
└─ Model History
   └─ Block (0)
```

| 方法 | 说明 |
| --- | --- |
| `op.drawing_navigator()` | 打开（已开则复用）左侧 Part Navigator 并返回对象 |
| `rows()` / `sheets()` / `views()` / `drawing_row()` | 读取树行 |
| `select(name)` / `right_click(name)` | 选中行 / 右键行 |
| `context_menu(name)` | 右键并返回菜单项（OCR） |
| `context_action(row, action)` | 右键并选择菜单项 |

NX 2606 实测右键菜单：

- **Drawing**：Grid、Monochrome、Update、Insert Sheet、Collapse、Filter
- **Sheet "Sheet 1"**：Update、View Dependent Edit...、Add Base View...、
  Add Drawing View...、Add Standard Views...、Edit Sheet...、Create Sketch...、
  Increment Sheet Revision、New 2D Component、Convert Drawing Sheet to Layout、
  Copy、Delete、Rename、Properties
- **视图行（Imported "Top@1"）**：Settings...、Edit...、Add Projected View...、
  Add Detail View...、Add Section View...、Add Section Line...、Add View Break...、
  View Alignment...、Update、Boundary...、View Dependent Edit...、
  Active Sketch View、Copy、Delete、Rename、Properties

## 3. Home 选项卡

`op.drafting_home().groups` / `.commands()` / `.open(name)` 提供记录到的六组命令：

- **Sheet**：New Sheet、Edit Sheet
- **View**：Base View、View Creation Wizard、Projected View、Section View、
  Detail View、Section Line、View Break、Break-out Section View、
  Unfolded Point and Angle Section View、Oriented Section View、
  Pictorial Section View、Half Pictorial Section View、Update Views、
  Move/Copy View、View Alignment、View Boundary、Secondary Geometry in View、
  View Dependent Edit
- **Dimension**：Rapid Dimension、Linear Dimension、Radial Dimension、
  Angular Dimension、Hole and Thread Callout、Chamfer Dimension、
  Ordinate Dimension、Thickness Dimension、Arc Length Dimension、Perimeter Dimension
- **Annotation**：Note、Feature Control Frame、Datum Feature Symbol、
  Surface Finish Symbol、Balloon、Datum Target、Weld Symbol、Edge Condition Symbol、
  Crosshatch、Area Fill、Image、Intersection Symbol、Target Point Symbol、Edit Annotation
- **Table**：Tabular Note、Parts List、Hole Table、Bend Table、Part Family Table、
  Routing Logical Legend、Tabular Label、More Gallery
- **Display**：Edit Settings

Update Views 是分体按钮，下拉菜单为 Update Views、Move/Copy View、View Alignment、
View Boundary、Secondary Geometry in View、View Dependent Edit。

对话框对象：

| 类 / 方法 | 记录到的字段 |
| --- | --- |
| `BaseViewDialog`（`op.open_base_view()`） | Part、View Origin（Specify Location）、Placement（Method Inferred / Tracking / Move View）、Model View to Use（Top/Front/Right/Back/Bottom/Left/Isometric/Trimetric）、Orient View Tool、Scale（10:1…1:10、Ratio、Expression）、Infer View Scale、Settings（Non-Sectioned）、Close |
| `ProjectedViewDialog`（`op.open_projected_view()`） | Parent View（Select View）、Hinge Line（Vector Option Inferred、Reverse Projected Direction）、Associative、View Origin、Placement（Method Hinge、Tracking、Associative Alignment、Move View）、Settings、Close |
| `UpdateViewsDialog`（`op.open_update_views()`） | Views（Select View (0)）、Views List（Top@1）、Show All Views in Drawing、Select All Out-of-Date Views、Select All Out-of-Date Automatic Update Views、OK / Apply / Cancel |
| `ViewBoundaryDialog` | Top@1、Break Line / Detail、Chain、Deselect Last、Anchor Point、Boundary Point、Included Points、Included Objects、Reset、Label on Parent、OK / Apply / Cancel |
| `SecondaryGeometryDialog` | View（Select View (0) / Views List / Show All Views in Drawing）、Components（Select and List Geometry / Primary / Secondary / Reset List to Global Setting / Select Component (0)）、OK / Apply / Cancel |
| `DraftingCommandDialog`（`op.open_drafting_command(name)`） | 通用停靠对话框：`controls()`、`has()`、`click_button()`、`find_line()` |

维度命令各自打开以命令名命名的停靠对话框（322 px）：References（Select …）、
Origin（Specify Location）、Place Automatically、Measurement/Method、Settings、Close。
标注命令（Feature Control Frame、Datum Feature Symbol、Area Fill、Intersection Symbol、
Target Point Symbol 等）有 Origin / Annotation View / Leader / Inherit / Settings /
OK / Apply / Cancel 或相近字段；Note、Balloon、Datum Target、Weld Symbol 等先进入
“Specify origin…” 视口提示。

**实测时发现的界面细节**

- `Base View` 在无图纸的零件上首次调用会先弹出（延迟数秒）`Base View` 对话框；
  放置后 NX 会自动再进入 `Projected View` 对话框（配合 Sheet 的
  `Base View Command` 设置）。
- `View Creation Wizard` 会先显示 `Work in Progress` 进度窗口（Stop 可中断）。
- `Edit Settings` 先打开 `Class Selection` 窗口（Select objects to edit settings，OK / Cancel）。
- `Note` 进入视口后底部显示 `Enter Text` 内联文本栏。
- 命令搜索的弹窗很窄，长命令名会被拆成两行（例如 Projected / View）；
  `_pick_search_result()` 会按查询词选择最长的匹配行。

## 测试

`tests/test_drafting.py`（9 个用例）覆盖：导出方法、尺寸/比例/模板/视图与
Home 组常量、分体搜索行匹配、Sheet 与 Base View 对话框字段解析、
DrawingNavigator 的视图行识别、Home 命令查找。

实机冒烟（NX 2606，夹具 `nx_drafting_manual.prt`，A3 Sheet 1 + Top 视图）：
Sheet 对话框读写 A4/1:2/Use Template/Units/Projection，Base View 读写
Isometric/1:2 并展开 Settings，Rapid Dimension 对话框能打开并读出 References /
Origin / Place Automatically 等控件，Drawing Navigator 能读出 Drawing / Sheet /
Imported 视图行。
