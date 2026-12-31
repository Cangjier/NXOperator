# NX 2606 Move Edge（移动边）对话框对象

`nxoperator.MoveEdgeDialog` 封装 NX 2606（Designcenter）**Synchronous Modeling → Move Edge**
命令的完整操作界面。全部动作通过真实鼠标/键盘和 OCR 完成，不调用 NX SDK。

## 打开

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
dlg = op.open_move_edge()
```

`open_move_edge()` 先查找已打开的 `Move Edge` 窗口；没有时用 Ctrl+Space 搜索
`Move Edge` 并点击 Commands 结果。命令首次打开为右上角 322 px 宽面板；选中边前后
默认高度约为 346 / 386 px。

## 对象

### `dlg.edge` — `MoveEdgeSelection`

- `count()`：`Select Edge (n)` 的 n。
- `select_at(x, y)`：激活拾取行，在视口点选一条边，返回 n。
- `clear()`：点击选择行的清除位置。
- `rule()`：当前 HUD 边规则。
- `open_rule_menu()`：返回 5 个规则并关闭菜单。
- `set_rule(name)`：切换规则。

5 个规则：`Single Edge`、`Connected Edges`、`Tangent Edges`（默认）、
`Feature Edges`、`Face Edges`。

### `dlg.hud` — `MoveEdgeHud`

- `rule()` / `rule_line()` / `visible()` / `open_rule_menu()` / `set_rule(name)`。
- `options()`：HUD 的组合框省略号按钮会打开 `Options`；返回
  `MoveEdgeHudOptions`，其 `chain_between_checked()`、`toggle_chain_between()`、
  `tangent_angle()`、`set_tangent_angle(value)`、`close()` 封装
  `Chain Between`、`Tangent Angle (Degrees)`、`Close`。`set_tangent_angle()`
  提交后 NX 自动关闭 Options（值保留，可再次打开读取）。
- `toggle_dialog()`：展开状态可用拾取行的 `...` 折叠为 HUD-only；HUD-only
  没有直接恢复按钮，封装用 Escape 取消后用命令搜索重新打开一个干净对话框，
  返回值表示当前是否有完整对话框。
- `dialog_visible()`。

`Options` 的默认值：`Chain Between` 关，`Tangent Angle (Degrees)` 0.5000。

### `dlg.transform` — `MoveEdgeTransform`

- `motion.mode()` / `mode()` / `set_mode(name)` / `motion.set_mode(name)`。
- `row_labels()` 列出当前激活的 `Specify ...` 拾取行。
- `row(label)` / `picker(label)` / `vector_row(label)` / `point_row(label)` /
  `csys_row(label)` 返回 `MoveEdgePicker`。
- `distance`, `angle`, `x`, `y`, `z` 是 `MoveEdgeValue` 数值字段。
- `reference` 是 `MoveEdgeChoice`（NX 本机观察只有 `Absolute - Work Part`）。
- `values()` 返回当前可见数值字段的字典。

9 种 Motion（NX 2606 顺序）：

| Motion | 动态控件 |
| --- | --- |
| Distance（默认） | Specify Vector；Distance；Settings |
| Distance-Angle | Specify Distance Vector；Specify Pivot Point；Distance；Angle |
| Distance between Points | Specify Origin Point；Specify Measurement Point；Specify Vector；Distance（只读） |
| Radial Distance | Specify Vector；Specify Axis Point；Specify Measurement Point；Distance |
| Point to Point | Specify From Point；Specify To Point |
| Rotate by Three Points | Specify Vector；Specify Pivot Point；Specify Start Point；Specify End Point |
| Align Axis to Vector | Specify From Vector；Specify Pivot Point；Specify To Vector |
| CSYS to CSYS | Specify From CSYS；Specify To CSYS |
| Delta XYZ | Reference；X；Y；Z；End Face Behavior；Preview |

所有模式都包含 Settings（End Face Behavior、Preview、Show Result）；Motion 菜单末尾
有 `Show Shortcuts` 切换项。

#### `MoveEdgePicker`

- `activate()` / `select_at(x, y)`：启用拾取行并点选视口对象。
- `reverse()`：点击矢量行的 Reverse Direction 按钮翻转方向。
- `open_vector_menu()` / `choose_vector(name)`：打开右侧矢量构造器菜单并选项。
- `toggle_dialog()`：点击拾取行 `...` 折叠/调整对话框。
- `open_vector_dialog()`：先折叠为 HUD，再点击 HUD 省略号打开标准二级 `Vector`
  对话框；返回 `MoveEdgeVectorDialog`（NXOperator `MoveObjectVectorDialog` 的
  子类，提供 `type_name()`、`open_type_menu()`、`choose_type()`、`reverse()`、
  `ok()`、`cancel()` 等标准操作）。

矢量构造器菜单（自上而下）：

`Inferred Vector`、`Two Points`、`Curve/Axis Vector`、`On Curve Vector`、
`Face/Plane Normal`、`XC-axis`、`YC-axis`、`ZC-axis`、`-XC-axis`、`-YC-axis`、
`-ZC-axis`、`View Direction`、`Show Shortcuts`。

`Show Shortcuts` 把图标菜单切换成带文字快捷键的列表（菜单保持打开）。封装保留
正负号，`_vector_canonical("-XC-axis")` 不会误匹配 `XC-axis`。

#### `MoveEdgeValue`

- `value()`：读取数值。
- `set(value)`：单击单元格，Home / Shift+End / Delete 清空，输入数值，Tab 提交。
  不使用 Ctrl+A，因为 NX 会同时全选视口中的边。
- `open_value_menu()`：打开字段箭头菜单；本机观察到 `Measure...`、`Formula...`、
  `f(x) Function...`、`Extended Text...`、`Reference`、最近值（如
  `10.0000[mm]`、`0.0000[mm]`）与 `Make Constant`。

### `dlg.settings` — `MoveEdgeSettings`

- `expand()` / `collapse()` / `expanded()`。
- `end_face_behavior`：`Extend`（默认）/ `Morph`。
- `set_end_face_behavior(behavior)`。
- `preview`（`MoveEdgeCheck`）与 `dlg.preview`：`checked()`、`enable()`、
  `disable()`、`set_checked(bool)`；`MoveEdgeCheck.checked()` 只读复选框内部像素，
  避免将未勾选的 Preview 误报为勾选。

### `dlg.footer` — `MoveEdgeFooter`

- `preview_enabled()`、`toggle_preview()`、`show_result()`、`ok()`、
  `apply()`、`cancel()`。
- 有效状态：选中 1 条边并自动推断矢量后 OK/Apply 可用。
- `Apply` 写入 `Move Edge (n)` 并保持对话框打开；`Cancel` 关闭但保留已 Apply 的
  特征；全新有效状态下 `OK` 提交并关闭。Ctrl+Z 可撤销已提交的 Move Edge。
- 若多选边不是单一端接链，Apply/OK 弹出模态提示
  `The edges must form a single end-connected chain.`。用 `alert_text()` 检测，
  `dismiss_alert()` 点击 alert 的 OK。

### 标题栏与菜单

- `dlg.dialog_options.open_menu()` 返回 7 项：`Move Edge (Less)`、
  `Move Edge (More)`、`Save Favorite`、`Save Favorite As...`、
  `Collapse Dialog`、`Reset`、`Help`。
- `set_style("Less"|"More")`、`collapse()`/`collapse_dialog()`、
  `expand()`/`expand_dialog()`、`collapsed()`、`reset()`、`help()`、
  `save_favorite()`、`save_favorite_as()`、`close()`。
- `Save Favorite` 初次无收藏时打开 `Save Favorite As...`（同一 322 × 275 窗口，
  含 Name / Description / OK / Cancel，由 `MoveEdgeFavoriteDialog` 表示）。

## 已验证的实机行为（NX 2606，1832 × 1026，英文 UI）

- 单条边上点 `Distance=12 mm`：Apply 后 Model History 新增 `Move Edge (2)`，实体
  顶前边沿自动推断方向移动 12 mm，相邻面延长；Cancel 后特征保留，Ctrl+Z 移除。
- 用 `Ctrl+A` 选 12 条边再 Apply：弹出上述“single end-connected chain”错误，未提交。
- 矢量子菜单选 `XC-axis`：矢量行显示 `XC`，状态栏为
  `XC-axis - vector direction of X-axis`；Reverse Direction 切换到 `-XC`。
- `Preview` 关闭时橙色边高亮和偏移预览消失，再开启恢复。
- `Distance-Angle`、`Distance between Points`、`Radial Distance`、`Rotate by Three
  Points`、`Align Axis to Vector` 在选中单边后会自动推断部分矢量/基点（绿色勾）；
  `Point to Point`、`CSYS to CSYS` 需要显式选择点/坐标系。

## 测试

```text
python -m unittest NXOperator.tests.test_move_edge -v
```

9 项离线测试覆盖标题、9 Motion 顺序及行布局、5 边规则、End Face 选项、矢量菜单
（含正负轴区分）、HUD Options、数值菜单、Footer、错误文本、导出与继承关系。
