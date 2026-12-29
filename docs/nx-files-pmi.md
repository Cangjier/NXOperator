# NX 2606 文件与 PMI 查看（nx-must #1007）

NX 2606 的对象封装位于 `nxoperator/files_pmi.py`，涵盖：

| 对象 | 入口 | 说明 |
|---|---|---|
| `FileMenu` | `op.open_file_menu()` | File 页签菜单：New... / Open... / Close / Save / Preferences / Print... / Plot... / Share / Import / Export / Utilities / Execute / Properties / Help / Exit；`submenu("Save" \| "Close" \| "Preferences")`；`choose(path)`；`open_new()` / `open_open()` / `open_properties()` |
| `NewFileDialog` | `op.open_new_dialog()` | 新建对话框：类别页签（Model / Route / DMU / Drawing / Layout / Simulation / Additive Manufacturing / Machining Line Planner / Manufacturing）、模板表（Model、Assembly、Shape Studio、Sheet Metal、Flexible Printed Circuit Design、Molded Part Design、PCB Exchange、Blank；Drawing 类别为 A0 - Size … A4 - Size、Blank）、Properties 面板（Name / Type / Units / Relationship / Description）、`set_name()` / `set_folder()`、`reference_part()`、`ok()` / `cancel()` |
| `OpenFileDialog` | `op.open_file_dialog()` | 打开对话框：文件类型只有 `Part Files (*.prt)`；`file_type()` / `file_types()`；`navigate_to()`；`options()` 打开 Assembly Load Options |
| `AssemblyLoadOptionsDialog` | `File > Preferences > Assembly Load Options...` 或 Open > `Options...` | Part Versions（From Folder / As Saved）、Scope > Load（All Components / No Components）、Option（Minimally Load - Lightweight / Fully Load）、Load Interpart Data、Load Behavior、Reference Sets、Bookmark Restore Options、Saved Load Options |
| `PartPropertiesDialog` | `op.open_part_properties()` | Displayed Part Properties：Attributes / Displayed Part / Mass / Part File / Preview；`part_file()` 解析 Header Status、Header Description、Machine Format、File Compression、Part File Format（NX 2606）、Part File Type（Default）、Creation Date/Time |
| `MbdNavigator` | `op.open_mbd_navigator()` | 左侧 MBD Navigator：Model Views（Standard 视图集：Back / Bottom / Front / Isometric / Left / Right / Top / Trimetric；`(Work, Displayed)` 标记活动视图）、PMI（Supplemental Geometry / Annotation / Dimension）、Section Views；`expand()` / `collapse()` / `context_menu()` / `add_view()` / `activate_view()` / `hide_pmi()` / `pmi_visible()` |

## 研究结论（NX 2606，1832×1026 英文界面）

### 1. 模型 / 装配 / 工程图文件

- 三者都是 `*.prt`；New 对话框模板表的 `Type` 列区分 `Modeling` / `Assemblies` / `Drawing`，`Relationship` 列区分 `Stand-alone` / `Reference Existing Part`。
- 模型：`New > Model > Model`，`Type: Modeling`，`Relationship: Stand-alone`。
- 装配：`New > Assembly`，`Type: Assemblies`，`Relationship: Stand-alone`，描述 “Example, starts add component”。装配 `.prt` 只保存组件引用；组件是独立的 `*.prt` 文件（如 `nx_ac_base.prt` / `nx_ac_cap.prt` / `nx_ac_post.prt`）。
- 工程图：`New > Drawing`，`Type: Drawing`，`Relationship: Reference Existing Part`；对话框底部是 `Part to Create a Drawing of`，默认填当前工作部件名，文件名自动生成 `<模型名>_dwg1.prt`。工程图打开后主窗口标题为 `Designcenter Drafting`，Home 页签为 Sheet / View / Dimension / Annotation / Table / Display。
- `File > Properties` 打开 Displayed Part Properties，Part File 页签：Part File Format `NX 2606`、Part File Type `Default`、Machine Format `NT x64`、File Compression `On`、Creation Date/Time。
- Open 对话框文件类型只有 `Part Files (*.prt)`；`Navigate to` 默认为 `Work Part Location`。

### 2. 装配与模型文件的配合

- `File > Save` 子菜单的提示直接说明了配合关系：
  - `Save`（Ctrl+S）：**Saves the work part and any modified components.**
  - `Save Work Part Only`：**Saves only the work part.**
  - `Save As...`（Ctrl+Shift+A）：**Saves the work part under a different name.**
  - `Save All`：**Saves all modified parts and all top level assembly parts.**
  - `Save Bookmark...`：保存装配上下文（组件可见性、加载选项、组件组）到书签文件。
- `File > Close` 子菜单有 `Save and Close` / `Save As and Close...` / `Save All and Close` / `Save All and Exit` / `Close and Reopen Selected Parts...` / `Close and Reopen All Modified Parts`。
- `Assembly Load Options`：Part Versions `From Folder`、Scope > Load `All Components`、Option `Minimally Load - Lightweight`；可展开 Load Behavior / Reference Sets / Bookmark Restore Options / Saved Load Options。
- 组件右键菜单（Assembly Navigator）含 `Make Work Part`、`Open in Window`、`Open Parent in Window`、`Open`、`Close`、`Update Structure...`、`Replace Reference Set`、`Show Lightweight`、`Show Exact`、`Add Component...`、`Make Unique...`、`Replace Component...`、`Move...`、`Suppression...`、`Hide`、`Show Only`、`Isolate in New Window`、`Show Constraints of Component` 等。

### 3. PMI 与视图的关系

- PMI 存在部件文件里，MBD Navigator 左树列出 `Model Views`（Standard 视图集，含 Back/Bottom/Front/Isometric/Left/Right/Top/Trimetric，活动视图标注 `(Work, Displayed)`）、`PMI`（Annotation / Dimension 等）和 `Section Views`。
- **PMI 按模型视图显示**：在 `nx_pmi_rapid_manual.prt` 中，`Trimetric` 视图显示 63.1 / Ø40 等 PMI 标注；`Model Views` 右键 `Add View` 生成并切换到 `Trimetric#1` 后标注不显示；再双击 `Trimetric` 视图标注重新显示。即：标注属于创建它的模型视图，切换视图决定 PMI 是否可见。
- PMI 注解右键菜单：`Hide` / `Delete` / `Suppress...`；PMI 页签的组：Dimension、Annotation、Table、Supplemental Geometry、Tools（Section View / Compare / Context）、Display（Resize / Position / Edit Settings）、Technical Data Package、Rule、Query、Advisor。
- PMI 页签的 `Section View` 是 `PMI Section View`（命令搜索中名为 `PMI Section View`）；NX 2606 的命令列表中没有名为 “PMI View” 的命令。
- 在 `nx_drafting_manual.prt` 打开的工程图中，视图与 PMI 在 Drafting 应用中显示；工程图 `.prt` 通过 `Reference Existing Part` 与模型文件关联。

## 测试

`tests/test_files_pmi.py`：22 个离线用例（目录常量、菜单/子菜单解析、模板解析、Part File 表格解析、导航树行解析、FileMenu / NewFileDialog / PartPropertiesDialog / AssemblyLoadOptionsDialog / MbdNavigator 对象行为），全部通过。
