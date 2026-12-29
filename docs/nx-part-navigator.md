# NX 2606 部件导航器（Part Navigator）操作手册

- 软件：Siemens Designcenter / NX 2606（英文界面，1832×1026），工作区 work-3
- 来源：nx-must issue [#1009](https://github.com/Cangjier/ai-cad/issues/1009)（部件导航器 / 装配导航器 / PMI 导航器，要更加细节）
- 模块：`nxoperator.part_navigator`（`PartNavigator` / `PartNavigatorSearch` / `PartNavigatorPropertiesDialog` / `FiltersDialog`）
- 夹具：`nx_pn_flange.prt`（法兰壳体，Model History 20 行：Datum Coordinate System (0)、Cylinder (1)/(2)、Sketch (3)、Extrude (4)、Cylinder (5)…(14)、Block (15)）
- 真实界面截图：见 `nx` release 的 `nx-part-navigator-manual.zip`

## 打开与面板

```python
op = NXOperator("Designcenter Modeling")
nav = op.part_navigator()        # 资源条图标 (窗口相对 32,353)，未打开则打开
nav.is_open()                    # Part Navigator 标题是否可见
nav.maximize()                   # 面板右上角 □：最大化（隐藏功能区）
nav.restore()                    # 最大化后的还原按钮
nav.close()                      # 再点一次资源条图标关闭
```

面板标题栏只显示 `Part Navigator` 与一个最大化/还原按钮；面板停靠在窗口左侧，
资源条上的 Part Navigator 图标是开关。

## 树与顶层节点

`History Modeling Mode` / `Model Views` / `Cameras` / `Model History` 四个顶层节点，
`Model History` 展开后是特征行。行文本形如 `Cylinder (7) "Cylinder (7) X"`：前半是
显示名，引号里是特征类型（重命名后仍然保留原类型）。

```python
nav.rows()               # PartNavigatorRow(kind="section"/"feature", name, text, x, y)
nav.sections()           # 四个顶层节点
nav.features()           # Model History 中的特征行
nav.feature_names()      # ['Datum Coordinate System (0)', 'Cylinder (1)', ...]
nav.row("Cylinder (5)")  # 名称查找（容忍 OCR 截断）
nav.select("Cylinder (5)")          # 单击行
nav.add_select("Cylinder (6)")      # Ctrl+单击：加选/减选
nav.expand("Model History")         # 选中后按 →（或 toggle_expand 点 +/- 折叠符）
nav.collapse("Model History")       # 选中后按 ←
nav.toggle_visibility("Cylinder (5)")  # 行前眼睛复选框（属性里的勾选框动作默认 Hide）
```

`C.` 列是 Current Feature（当前特征），`U.` 列是 Up to Date；窗口底部状态栏在
回滚时显示 `Current feature: Cylinder(8)`。

## 特征行右键菜单

`PART_NAVIGATOR_FEATURE_MENU`（NX 2606 英文界面，按显示顺序）：

| 项 | 说明 |
|---|---|
| `Hide` / `Hide Parents` | 隐藏该特征/其父特征产生的几何（菜单首行随当前可见性变化） |
| `Edit Parameters...` | 打开该特征参数；**双击行**同样是编辑（NX 停靠的编辑窗口） |
| `Edit with Rollback...` | 回滚到该特征并处于编辑状态（功能区命令面板显示 `Click Stop to Interrupt`） |
| `Suppress` / `Unsuppress` | 抑制后行变灰、`U.` 勾消失；再次右键变为 `Unsuppress` |
| `Reorder Before` ▸ / `Reorder After` ▸ | 子菜单列出可重排到的特征（`Cylinder(2)`…`Block(15)`） |
| `Feature Group` | 多选后把所选特征组成特征组（对话框：`Embed Feature Group Members`、`Make This Group Active`、`Output:Timestamped Feature Group`、OK/Apply/Cancel） |
| `Replace...` | 替换特征 |
| `Assign Feature Color` | 右侧停靠面板：`Select Feature (1)`、`Feature Color` 调色板、`Related Features`、Settings、OK/Apply/Cancel |
| `Show Dimensions` | 在视口显示该特征尺寸 |
| `Make Current Feature` | 把当前特征设为该特征，其后特征回滚、变灰 |
| `Extract Body Here` | 打开 Extract Geometry（Body 类型）从该特征提取体 |
| `Select Whole Branch` | 选中整条分支（父+子），状态栏 `total n` |
| `Filter` ▸ | 视图过滤子菜单（见下） |
| `Copy` / `Delete` / `Rename` / `Browse` | 复制 / 删除 / 就地重命名（行变为编辑框）/ 浏览定位 |
| `Information` | 独立 `Information` 窗口：Owning part、Feature Type、参数、表达式、Parent(s) |
| `Properties` | 特征属性 |

```python
nav.context_menu("Cylinder (5)")                 # 读取菜单项列表
nav.context_action("Cylinder (5)", "Suppress")   # 执行菜单项
nav.submenu("Cylinder (5)", "Filter")            # Filter 子菜单
nav.submenu("Cylinder (5)", "Reorder Before")    # 可重排到的特征列表
nav.edit("Cylinder (5)")                         # 双击编辑
nav.rename("Cylinder (5)", "Cylinder (5) X")
nav.make_current("Cylinder (8)")                 # 其后特征回滚
nav.make_last_current()                          # 导航器菜单：Make Last Feature Current
nav.select_whole_branch("Cylinder (8)")
nav.edit_with_rollback("Cylinder (8)")
nav.extract_body_here("Cylinder (8)")
nav.show_dimensions("Cylinder (8)")
nav.assign_feature_color("Cylinder (8)")
nav.add_to_group(["Cylinder (8)", "Cylinder (9)"])
nav.information("Cylinder (5)")                  # 返回 Information 窗口文本
```

`Filter` 子菜单（`PART_NAVIGATOR_FEATURE_FILTER_MENU`）：`Remove All of Type`、
`Remove All of This Category`、`Remove Selected Features`、`Remove All Other Types`、
`Remove All of Other Categories`、`Remove All Below Timestamp`、`Remove All Above Timestamp`。
它们只改变树的显示，不改模型。

`Model History` 文件夹右键只有 `Filter`（子菜单 `Remove Item` / `Remove All But Item`）。

## 导航器（空白区/列头）右键菜单

`PART_NAVIGATOR_MENU`：

| 项 | 说明 |
|---|---|
| `Find Current Feature` | 定位当前特征 |
| `Make Last Feature Current` | 仅当当前特征不是最后一个时出现 |
| `Clear Information Alerts` / `Clear Warning Alerts` | 清提示/警告 |
| `Timestamp Order` | 时间戳顺序（复选标记） |
| `Apply Filter` | 应用 `Use Filter` 选中的过滤条件 |
| `Remove Top Nodes` ▸ | `History Modeling Mode` / `Model Views` / `Cameras` / `Model History` |
| `Use Filter` ▸ | `Only Failed Features`、`Only Features With Information`、`Only Features With Warnings`、`Only Suppressed Features`、`No Suppressed Features`、`Remove Up-to-Date Features` |
| `Filter Settings...` | 打开 `Filters` 窗口 |
| `Export to Browser` / `Export to Spreadsheet` | 导出导航树 |
| `Columns` ▸ | 列管理（`Name`、`Current Feature`、`Up to Date`、`Feature Type`、`Timestamp`、`Layer`、`Color`、`Status`、`Parent Interface`、`Created`、`Modified`、`Comment`、`Requirement ID`、`Part Name`、`Value`、`Created By`、`Modified By`、`Alerts`、`View Representation`、`Sheet Number`、`Sheet Revision`、`Sheet Effectivity`、`Arrangement`、`Formula`、`Publish for Disclosure`、`Disclosure Purpose`、`Mass`、`Mass Status`、`Mass Source Type`、`Configure...`） |
| `Properties` | 打开 `Part Navigator Properties` 窗口 |

```python
nav.menu_items()                     # 读导航器菜单
nav.menu_action("Filter Settings...")  # 执行导航器菜单项
nav.menu_submenu("Columns")          # 读列目录
nav.columns()                        # 同上（自动关闭菜单）
nav.toggle_column("Feature Type")    # 勾选列（表格新增 Feature… 列）
nav.menu_submenu("Use Filter")
nav.apply_filter("Only Suppressed Features")  # 过滤后配合 Apply Filter
nav.remove_top_node("Model History")
```

## 搜索 / 依赖 / 详情 / 预览（底部四个折叠区）

```python
sp = nav.search_panel()
sp.input("Cylinder")        # 搜索框输入，Autocomplete 下拉列出 Cylinder (1)/(2)/(5)/(6)/(7)/(8)…
sp.autocomplete()           # 读下拉候选
sp.submit()                 # Enter：匹配项在树和视图中高亮
sp.next_match() / sp.previous_match() / sp.clear()   # 右侧图标按钮

nav.open_dependencies(); nav.dependency_rows()   # 选中特征的 Children / Parents 树
nav.open_details();      nav.details_rows()       # Parameter / Value / Expression 表
nav.open_preview();      nav.preview_text()       # NX 2606 该特征显示 "No preview available"
```

`Search` 输入 `Cylinder` 后下拉出现候选与布尔搜索提示（含 `for AND`）；输入不存在
名字显示 `No matches`。`Details` 展开后表格为三列 `Parameter / Value / Expression`，
`Preview` 对该特征显示 `No preview available`。

## 属性与过滤设置对话框

```python
props = nav.properties()      # Part Navigator Properties
props.tabs()                  # ['General', 'Columns']
props.labels()                # {'Name Display': 'System and User', 'Sort Method': 'Default',
                              #  'Feature Check Box Action': 'Hide'}
props.set_option("Allow Drag and Drop Reorder", checked=True)
props.ok() / props.apply() / props.cancel()

filters = nav.filter_settings()   # Filters
filters.tabs()                    # ['Current', 'Saved']
filters.criteria()                # ['Everything']
filters.close()
```

`General` 页复选项：`Automatically Scroll to Selection`、`Automatically Collapse Groups`、
`Allow Drag and Drop Reorder`（默认勾选）、`Name Display`（System and User）、
`Sort Method`（Default）、`Feature Check Box Action`（Hide）、Font Colors：
`Parent Objects` / `Child Objects`、Unused Items Folder：`Hide Objects when Used`。

`Filters` 窗口：`Current` / `Saved` 两页，列表 `Everything`，`Add Filter By`
下拉 `Feature Category`（值 `Datums`），`+` / `-` 增加/删除条件，`Close` 关闭。
窗口底部提示：`Choose filter criteria to add or edit existing criteria`。

## 已验证行为

1. 隐藏一个中段特征（如 `Cylinder (7)`）会把该特征产生的体隐藏，视口只剩基准与草图；
   再次点击复选框恢复。
2. `Suppress` 后该行变灰、`U.` 列勾消失；右键菜单变为 `Unsuppress`。
3. `Make Current Feature` 后其后的特征（Cylinder (8)…Block (15)）变灰回滚，视口只显示
   到该特征为止的模型，状态栏 `Current feature: Cylinder(8)`；`Make Last Feature Current`
   可恢复全部。
4. `Select Whole Branch` 选中该特征及其父/子，状态栏显示 `total 7`。
5. `Edit Parameters` / 双击打开的编辑窗口停靠在窗口右侧，标题是特征类型
   （`Cylinder`），内容为 Axis / Diameter / Height / Boolean / Settings / OK / Cancel；
   `Edit with Rollback` 在功能区显示 `Click Stop to Interrupt`。
6. `Assign Feature Color` 在右侧停靠，`Feature Color` 是 16×10 调色板。
7. `Rename` 就地编辑：Ctrl+A → 输入新名 → Enter；行显示 `新名 "原类型(序号)"`。
8. 列管理 `Columns` 勾选 `Feature Type` 后表格出现 `Feature…` 列，显示 `DATUM`、
   `CYLINDER`、`SKETCH`、`EXTRUDE`、`BLOCK` 等类型。
9. `Export to Browser` 在浏览器打开表格；`Export to Spreadsheet` 打开电子表格。
