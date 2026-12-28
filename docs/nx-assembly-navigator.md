# NX 2606 Assembly Navigator 与 Assemblies 选项卡

`nxoperator.assembly_navigator` 封装 nx-must issue [#957](https://github.com/Cangjier/ai-cad/issues/957)
要求的两个界面组件：

* **Assembly Navigator**（左侧停靠树）→ `AssemblyNavigator`
* **Assemblies 选项卡**（ribbon 上 7 组命令与 5 个 `More` 下拉）→ `AssembliesTab`

采集环境：Siemens Designcenter / NX 2606（英文界面，1832×1026），夹具
`nx_ac_manual_result.prt`（4 个组件 + 1 条 Distance 约束）。全部行为均为
OCR + 真实鼠标/键盘实测，不使用 NXOpen / journal。

## API

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
nav = op.open_assembly_navigator()   # 已打开时直接返回对象

nav.rows()                # [NavigatorRow(...), ...] 顶层到末行
nav.component_names()     # ['nx_ac_base x 2', 'nx_ac_cap', 'nx_ac_post']
nav.constraint_rows()     # ['Distance (NX_AC_POS...']
nav.root_row()            # 根装配行
nav.select("nx_ac_cap")
nav.expand("Constraints") / nav.collapse("Constraints")
nav.context_menu("nx_ac_cap")          # ['Make Work Part', 'Open in Window', ...]
nav.context_action("nx_ac_cap", "Hide")
nav.options_menu()                     # 空白区选项菜单（navigator options）
nav.columns()                          # Columns 子菜单的 40 列
nav.toggle_option("Include Constraints")
nav.toggle_visibility("nx_ac_cap")     # 行复选框（组件显示/隐藏）
nav.rename("nx_ac_cap", "CAP")
nav.properties("nx_ac_cap")            # 返回 Component Properties 窗口
nav.preview() / nav.dependencies()     # 底部 Preview / Dependencies 折叠面板

tab = op.assemblies_tab()
tab.activate()
tab.groups()                           # ['Base', 'Position', 'Component', ...]
tab.commands()                         # 记录的命令清单
tab.more_menu("Position")              # Position 组的 More 下拉项
tab.gallery("Joints and Couplers")     # ['Hinge', 'Slider', ...]
tab.click_command("Fix")
tab.close_command()
```

`NavigatorRow` 字段：`kind`（`sections` / `component` / `constraint` /
`constraints_folder`）、`name`（去除图标后的 OCR 文本）、`text`、`x`、`y`。

## Assembly Navigator 组件构成（NX 2606 实测）

| 部位 | 内容 |
| --- | --- |
| 标题 | `Assembly Navigator`（资源条图标在窗口相对 (32,228)） |
| 列头 | `Descriptive Part Name`（排序箭头 ▲）、`Info`、`R.`、`N.`；列可滚动/冻结 |
| 树节点 | `Sections` 文件夹 → 根装配行（`name (Order: Chronological)`，`[−]` 展开框 + 复选框 + 装配图标）→ `Constraints` 文件夹（`+`/`−`，含约束行，如 `Distance (NX_AC_POS...)`）→ 组件行（复选框 + 零件图标，多次引用显示 `name x 2`） |
| 行复选框 | 勾选 = 组件显示；点击后勾选变浅、整行图标/文字变灰，视口隐藏该组件；再次点击恢复 |
| 悬停工具条 | 指针停到组件行时行的上方出现一排快捷图标（橙色 Add Component / Make Unique / Delete 等） |
| 底部 | `Preview` / `Dependencies` 两个折叠面板；`Dependencies` 展开为 Children / Parents 树 |
| 状态栏 | `Select an object to perform an action, or double-click for the default action` |
| 视口联动 | 选中树行时组件/约束在视口高亮（橙色）；双击执行默认动作；右键打开上下文菜单 |

### 六个右键菜单（全部实测）

组件行（`ASSEMBLY_COMPONENT_MENU`）：Unpack、Make Work Part、Open in Window、
Open Parent in Window、Open ▸（Component Partially / Component Fully）、
Close ▸（Part / Reopen Part）、Update Structure...、Replace Reference Set ▸
（MODEL / Entire Part / Empty）、Show Lightweight、Show Exact、Add Component...、
Make Unique...、Replace Component...、Move...、Suppression...、Hide、Show Only、
Isolate in New Window、Show Constraints of Component、Cut、Copy、Delete、
Show Degrees of Freedom、Properties。

根装配行（`ASSEMBLY_ROOT_MENU`）：Select Assembly、Update Structure...、
Arrangements ▸、Navigator Order ▸（Chronological / Alphanumeric / Alphabetic /
Reorder Components... / Edit Orders in Part...）、Hide、Show、Show Only、Properties。

约束行（`ASSEMBLY_CONSTRAINT_MENU`）：Edit...、Cycle Solution、Convert To ▸
（Touch / Angle / Parallel / Perpendicular / Align/Lock）、Make Driven、Suppress、
Rename、Hide、Delete、Load Constrained Geometry、Arrangement Specific ▸、
Edit in Arrangements...、Information。

Constraints 文件夹（`ASSEMBLY_CONSTRAINTS_FOLDER_MENU`）：Show All Constraints、
Hide All Constraints、Display Constraints in Graphics Window（✓）、
Display Suppressed Constraints in Graphics Window（✓）、Load Constrained
Geometry、New Constraint Group...。

Sections 文件夹（`ASSEMBLY_SECTIONS_MENU`）：New Section...。注意：本机 NX 2606
实测点击 New Section... 后进入 `Choose Sectioning Options`，随后弹出
`Fatal error detected - unable to continue. Unhandled operating system exception: c0000005`，
NX 进程退出；该命令在本环境的可用性需另行确认（证据 release 中保留截图）。

空白区 / 选项菜单（`ASSEMBLY_NAVIGATOR_OPTIONS`）：前 10 项为可勾选过滤
（Include Suppressed Components、Include Non-geometric Components、
Include Reference-only Components、WAVE Mode、Include Constraints ✓、
Include Sections ✓、Show Component Groups、Filter Partitions、Filter Components、
Filter Constraints），之后为 Find Component、Find Work Part、Collapse All、
Expand All Components、Expand to Selected / Visible / Work / Loaded、Pack All、
Unpack All、Export to Browser、Export to Spreadsheet、Update Structure...、
Columns ▸、Unfreeze Column、Properties。

Columns 子菜单（`ASSEMBLY_NAVIGATOR_COLUMNS`）共 40 列：Descriptive Part Name、
Requirements Validation Status、Info、Component Name、Reflect、Part Name、
Read-only、Modified、Position、Count、Reference Set、Up to Date、File Description、
Units、Mass (lb)/(g)/(kg)、Mass Status、Mass Source Type、Center of Mass (X/Y/Z)、
Color、Layer、Shape、Arrangement、Position Control、Suppression Control、Filtered、
Multi-CAD、Product Interfaces、Alerts、Callout、Quantity、Load State、
Check-Mate Result、Representation、Secondary Geometry、Navigator Order；
初始勾选：Descriptive Part Name、Read-only、Modified、Count、Reference Set。

### Component Properties 窗口

右键组件 → Properties 打开标题为 `Component Properties` 的独立窗口，尺寸
700×938（右侧）。页签：`Assembly Attributes`、`Mass`、`General`、`Parameters`。

* General：`Load Status: Minimally Loaded`、Hidden、Layer Option
  （Original Layer / Layer）、Specific Component Color / Translucency /
  Partial Shading / Line Style / Line Width、Component is Non-Geometric、
  Quantity / Quantity Type / Number，`Information` 区，底部 `OK` / `Apply` / `Cancel`。
* Parameters：`Position in the Used Arrangement`（Individually Positioned /
  Uses Shared Position）、`Active Arrangement:`、Part Family、`Update`、
  `Edit Criteria`、`Information`。

## Assemblies 选项卡（NX 2606）

应用入口：标题栏应用下拉（窗口相对 (1150,15)）勾选 `Assemblies` 复选框；
复选框为像素判定（勾选时框内暗像素 > 30）。勾选后点击 `Assemblies` 页签。
未勾选时命令区仍显示但全部置灰。

分组与可见命令（`ASSEMBLIES_TAB_GROUPS`）：

| 分组 | 可见命令 |
| --- | --- |
| Base | Add Component、New Component、New Parent Assembly、New DMU Workset |
| Position | Joints and Couplers（画廊）、Fix、Touch、Parallel、Concentric、Distance、Bond、Auto Align、Align、Perpendicular、Align/Lock、Angle、Center、Move Component、Label as Modeling Component、Arrangements、More |
| Component | Pattern Component、Make Unique、Mirror Assembly、Duplicate Component、More |
| Context | Reference Sets、Show Only、More |
| Interpart Links | WAVE Geometry Linker、More |
| Clearance | 3 个图标（New Set / Batch Analysis / Browser 入口，见 More）＋ More |
| Explosions | Explosions、More |
| Sequence | Sequence、More |

五/六个 `More` 下拉（`ASSEMBLIES_TAB_MORE`）：

* **Position**：Update（Delay Assembly Constraints Update、Update Assembly
  Constraints）；Position（Show All Constraints、Hide All Constraints、
  Show Constraints of Component、Show Degrees of Freedom、Show and Hide Constraints、
  Remember Constraints、Create Persistent Constraints、Arrangement Target for
  Current Work Part）。
* **Component**：Part Family Update、Replace Component、Deform Component、
  Suppression（Edit Suppression State、Suppress Component、Unsuppress Component）。
* **Context**：Work on Assembly、Reference Set、Replace Reference Set、Show and
  Hide、Find Components、Hide Components in View、Show Components in View、
  Open by Proximity、Isolate in New Window、Show Product Outline、Save、Save Context、
  Restore Context。
* **Interpart Links**：Manage（Associativity Manager、WAVE Interface Linker、
  Product Interface、Interpart Link Browser、Relations Browser、Interpart Navigator、
  Load Interpart Data、WAVE Relinker）、PMI（WAVE PMI Linker）、Synchronize
  （Synchronize Links）。
* **Clearance**：Clearance Set（Set、Batch Analysis、Copy、Edit Set（灰）、
  Delete（灰））；Analysis（Report、Store Component Visibility、Save Report、
  Summary、Study Clearance Violations（灰）、Restore Component Visibility、
  Save Bookmark）；Nodes（Redraw Studied Nodes、Reset All Nodes）。

### 实机验证过的命令面板（节选）

* **Joints and Couplers**：点开为画廊：Hinge、Slider、Cylindrical、Ball、Gear、
  Rack and Pinion、Cable。
* **Fix**：`Geometry to Constrain` → `Select Object (n)`，OK / Apply / Cancel。
* **Touch / Parallel / Align**：`Select Motion Object (n)` /
  `Select Stationary Object (n)`、`Prefer Center/Axis Over Object`（默认勾选）、
  `Reverse Direction`、OK / Apply / Cancel。
* **Concentric / Perpendicular / Align/Lock**：Motion / Stationary 两行 +
  `Reverse Direction`，OK / Apply / Cancel。
* **Bond**：`Geometry to Constrain` → `Select Objects (n)`，OK / Apply / Cancel。
* **Auto Align**：`Select Two Objects (n)`、`Prefer Center/Axis Over Object`、
  `Reverse Last Constraint`、Close。
* **Angle / Distance**：与 Distance 一致（Angle 本次未成功单独截图，界面结构
  见 Distance 手册 `docs/nx-assembly-distance-dialog.md`）。
* **Label as Modeling Component**：`Component to Label` → `Select Component (n)`，
  OK / Cancel。
* **New DMU Workset**：打开 `Create Workset` 独立窗口。
* **Make Unique**：`Component to Make Unique` → `Select Component (n)`、
  `Name Unique Parts` 复选、OK / Apply / Cancel。
* **Mirror Assembly**：`Mirror Assemblies Wizard`（Mirror Steps：Welcome /
  Select Components / …，`< Back` / `Next >` / `Cancel`）。
* **Duplicate Component**：`Component to Duplicate` → `Select Component (n)`、
  `Location` → `Select Location (n)`、`Cycle Solution`、OK / Cancel。
* **Reference Sets**：`Reference Sets in Work Part` → `Select Object (n)`、
  `Reference Set Name`、`Add New Reference Set`、参考集列表（Entire Part / Empty / …）、
  `Set as Current`、`Properties`、`Information`、`Settings`（Add Components
  Automatically）、Close。
* **Show Only**：先弹 `Class Selection`（Objects / Select Objects (n)、Select All、
  Invert Selection、Other Selection Methods、Select by Name、Select Chain、
  Up One Level、Filters、OK / Cancel）。
* **Arrangements**：独立窗口 `Assembly Arrangements`（`Arrangement 1 (Default)` …）。
* **Explosions**：停靠面板，列 `Name` / `Used in Views` / `Work`。
* **Sequence**：独立窗口 `Designcenter Assembly Sequence`（No Checking /
  Highlight Measurement、Set Current、Frame、Playback、Speed、Acknowledge
  Collision、Checking Type（Facet/Solid）、Measurement Update Frequency、
  Acknowledge Measurement Violation、Playback / Collision / Measurement 页签）。
* 既有手册覆盖的命令（Add Component、New Component、New Parent Assembly、
  Pattern Component、Move Component、WAVE Geometry Linker、Clearance、Distance）
  见 `docs/nx-add-component-dialog.md`、`docs/nx-new-component.md`、
  `docs/nx-new-parent-assembly.md`、`docs/nx-assembly-distance-dialog.md` 与
  `docs/nx-pick-component.md`。

## 实机采集注意事项

* NX 的命令面板（OK / Apply / Cancel 型）**不会**被 Esc 关闭，且会阻塞后续命令；
  对象提供 `AssembliesTab.close_command()`，按标题找非主窗口并点击
  `Cancel` / `Close` / `OK`。本模块的所有集成脚本须在每条命令后调用它。
* OCR 对根节点常截断括号后缀（`nx_ac_manual_result (Orde...`），行查找按
  去空白/去连字符的子串匹配，并允许反向包含。
* `New Section...` 的崩溃见上文；`Sections` 的其余功能未在本轮展开。
* 对话框/面板文字标题与字段以 issue #957 的 NX 手册截图为准；本模块只记录
  实测到的菜单/分组/命令清单。
