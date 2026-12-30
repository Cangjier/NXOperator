# NX 2606 草图 Chamfer（倒斜角）对话框对象化

NX 2606 的草图倒斜角命令 **Home > Curve > Chamfer**（命令搜索 `Ctrl+Space` → `Chamfer`）
是一个停靠在图形窗口右上角的 **322 px 宽**对话框（高度随方法变化：Symmetric 351、
Asymmetric / Offset and Angle 378）。它不是一次性的：每完成一个倒斜角命令都保持运行，
可以连续创建多个倒斜角。

`nxoperator.sketch_chamfer.SketchChamferDialog` 把该界面的每个控件与操作都做成对象，
入口是 `NXOperator.open_sketch_chamfer()`：

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
dlg = op.open_sketch_chamfer()          # 已打开则直接返回，否则 Ctrl+Space Chamfer

dlg.method()                            # "Symmetric" / "Asymmetric" / "Offset and Angle"
dlg.set_method("Asymmetric")
dlg.field("Distance 1").set(10)         # 数值框：双击数值 → 输入 → Enter → 点静态标签
dlg.field("Distance 2").set(4)
dlg.trim.checked()                      # Trim Input Curves 勾选状态（像素读取）
dlg.trim.set(False)                     # 关掉 Trim Input Curves
dlg.create((x1, y1), (x2, y2), (xc, yc))  # 第一条线、第二条线、倒斜角位置点
dlg.close()                             # 底部 Close（结束命令）
```

## 界面对象

| 成员 | 含义 |
| --- | --- |
| `trim` | **Curves to Chamfer > Trim Input Curves** 复选框：`checked()` / `click()` / `toggle()` / `set(bool)`。勾选时修剪两条输入线；不勾选时保留原线。 |
| `method()` / `set_method(name)` / `method_menu()` | **Offsets > Chamfer** 下拉框：`Symmetric`、`Asymmetric`、`Offset and Angle`。换方法后对话框高度变化，对象自动刷新。 |
| `fields()` / `field(name)` | 当前方法的数值框。`Distance`（Symmetric）、`Distance 1` / `Distance 2`（Asymmetric）、`Distance` / `Angle`（Offset and Angle）。字段对象：`value()`（OCR 读数）、`point()`、`set(v)`。 |
| `units()` | **Distance 行**的单位下拉（mm 等）；打开读取后自动关闭。 |
| `locked()` / `set_locked(bool)` | Distance 左侧的锁图标。锁定时锁定当前距离表达式。 |
| `location` | **Chamfer Location** 组：`mode()`（`Specify Point` / `Inferred Point`）、`menu()`（闪电下拉的选项）、`choose(name)`、`specify_point()`（点靶心图标）、`clear_point()`。 |
| `groups` | 三个可折叠组头（**Curves to Chamfer** / **Offsets** / **Chamfer Location**），`toggle_group(name)` 折叠或展开。 |
| `gear_menu()` / `gear_items()` / `reset()` / `help()` | 标题栏齿轮 **Dialog Options**：`Save Favorite`、`Save Favorite As...`、`Collapse Dialog`、`Reset`、`Help`（F1）；`?` 按钮打开帮助。 |
| `close_button` / `close()` / `close_x()` / `cancel()` | 底部 **Close**（结束命令）、标题栏 X、Esc。命令没有 OK/Apply/Cancel。 |
| `pick(x, y)` / `pick_first` / `pick_second` / `pick_location` | 视口真实拾取：第一条线、第二条线、位置点（`Select object to infer point`）。 |
| `create(first, second, location, ...)` / `configure(...)` | 完整流程：先设方法/距离/Trim，再依次拾取两条线与位置点；NX 在预览阶段要求 Enter 时自动确认。 |
| `prompt()` / `at_first_line()` / `at_second_line()` / `at_location()` | 状态栏提示：`Select first line or an intersection to chamfer` → `Select second line to chamfer` → `Select object to infer point`。 |

## 实机观察（NX 2606，1832×1026，DPI 1）

1. **入口**：草图任务的 Home > Curve 组 → **Chamfer**；或 `Ctrl+Space` 搜索 `Chamfer` 后回车。
   搜索结果里另有独立的 **Resize Chamfer Curve**（调整已有倒斜角的距离），它不属于本对话框。
   通过修改 Distance 字段和拾取线、点来使用本对话框。
2. **钻取式操作**：命令默认 `Symmetric`、`Trim Input Curves` 勾选、Distance 2 mm；三个组
   （Curves to Chamfer / Offsets / Chamfer Location）都可点击组头折叠。
3. **三次视口拾取**：点第一条线（Select Lines (1)）→ 点第二条线（Select Lines (2)，
   组内 Specify Point 行变为可拾取）→ 在斜角所在角附近点一下（`Select object to infer point`）。
   NX 显示带 Distance HUD 与“尺寸”控件的**预览**；按 Enter 提交预览（若预览无需确认则直接创建）。
   完成后 Select Lines 归零，命令保持运行，可立刻做下一个倒斜角。
4. **位置点（help point）**：第三个点不改变 Distance，它决定在两条线的交点的哪一侧生成倒斜角；
   NX 的 SketchChamferBuilder 把它叫 helpPoint。
5. **三种方法**：
   - `Symmetric`：一个 `Distance`，两条线上等长；
   - `Asymmetric`：`Distance 1`（第一条选中的线）、`Distance 2`（第二条线）；
   - `Offset and Angle`：`Distance`（第一条线）+ `Angle`（倒角线相对第一条线的角度，默认 45°）。
6. **Trim Input Curves**：勾选时两条输入线在倒角端点处被修剪；不勾选时保留原线，仅添加倒角线。
7. **数值编辑**：NX 的编辑框忽略 Ctrl+A；先**双击**数值选中，再输入并按 Enter。编辑后点击对话框里的
   静态 `Chamfer` 标签把键盘焦点还给视口，否则下一次视口点击会被当作“结束编辑”。
8. **单位/锁**：Distance 行右侧 `mm` 下拉在当前毫米部件里只有 `mm`；左侧锁图标锁定数值。
9. **Chamfer Location 下拉**：`Specify Point`（默认，视口取点）与 `Inferred Point`（由线序/推断决定）。
   该下拉的弹出列表很小，OCR 可能只稳定读出 `Inferred Point`。
10. **齿轮菜单**：`Save Favorite`、`Save Favorite As...`、`Collapse Dialog`、`Reset`、`Help`。
    用 Esc 会同时结束命令，所以关闭菜单要在齿轮上再点一次。

## 截图与离线测试

- 实机截图与 NX 操作手册：`nx-sketch-chamfer-manual.zip`（release tag `nx`）。
- 离线测试：`tests/test_sketch_chamfer.py`（10 项：常量、方法/字段、Trim 像素读取、数值编辑、
  完整拾取流程、齿轮菜单）；`python -m unittest tests.test_sketch_chamfer`。
