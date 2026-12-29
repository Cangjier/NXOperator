# NX 2606 草图 Fillet（圆角）对话框对象化

NX 2606 的草图圆角命令 **Home > Curve > Fillet** 是一个停靠在图形窗口右上角的
迷你对话框（180×96）加视口里的 **Radius** HUD。它不是一次性对话框：每放置一个
圆角命令都保持运行，可以连续创建多个圆角。

`nxoperator.sketch_fillet.SketchFilletDialog` 把界面的每个控件与操作都做成对象，
入口是 `NXOperator.open_sketch_fillet()`：

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter")
dlg = op.open_sketch_fillet()          # 已经打开则直接返回，否则 Ctrl+Space Fillet

dlg.method                              # "Trim" / "Untrim"
dlg.set_method("Untrim")
dlg.delete_third_curve.set(True)        # 3 曲线圆角：删除第三条曲线
dlg.create_alternate_fillet.set(True)   # 预览互补圆角
dlg.radius.set(10)                      # Radius HUD
dlg.pick(570, 404)                      # 选第一条曲线
dlg.pick(621, 440)                      # 选第二条曲线 -> “Place fillet ...”
dlg.pick(616, 406)                      # 放置点
dlg.close()                             # 标题栏 X（结束命令）
```

也可以一次完成整个圆角：`dlg.two_curve_fillet((x1, y1), (x2, y2), (xp, yp), radius=10)`。

## 界面对象

| 成员 | 含义 |
| --- | --- |
| `method` (`trim` / `untrim`) | **Fillet Method** 的两个按钮（Trim / Untrim），是互斥的一组。`dlg.method()` 返回当前选中项。 |
| `delete_third_curve` | **Options > Delete Third Curve** 开关：3 曲线圆角时删除第三条曲线（NX 会补上相切约束）。 |
| `create_alternate_fillet` | **Options > Create Alternate Fillet** 开关：预览互补圆角；也可以放置时按 Page Up / Page Down。 |
| `radius` | 视口 **Radius** HUD：`value()` 读取、`set(v)` 替换数值、`label()` 取 OCR 行。 |
| `pick(x,y)` / `hover(x,y)` / `drag(...)` | 视口拾取（真实鼠标）：点曲线、悬停预览、按住左键拖过曲线。 |
| `complement("pagedown"|"pageup")` | 切换互补圆角。 |
| `prompt()` / `at_placement()` | 读取状态栏提示；两曲线选中后提示为 `Place fillet or browse over a curve for 3-curve fillet`。 |
| `gear_menu()` / `gear_items()` / `collapse()` / `expand()` | 标题栏齿轮菜单：**Collapse Dialog** / **Close**；对话框可折叠成标题条。 |
| `close()` / `cancel()` | 标题栏 X / Esc 结束命令。 |
| `two_curve_fillet(...)` / `three_curve_fillet(...)` | 完整的 2 曲线 / 3 曲线圆角流程。 |
| `message_lines()` / `dismiss_message()` | 读取并关闭 `Unable to solve fillet` 一类的 Fillet 错误框。 |

开关按钮的选中状态不是文字，而是按钮内部的浅灰底色；`selected()` 对按钮内部
采样像素来读回状态（悬停底色更浅，纯白为未选中）。

## 实机观察（NX 2606，1832×1026，DPI 1）

1. **入口**：草图环境的 Home > Curve 组 → **Fillet**；Ctrl+Space 命令搜索 `Fillet`
   同样打开。迷你对话框默认 **Trim**，两个 Options 开关默认都关闭。
2. **对话框**：只有 Fillet Method（Trim / Untrim）和 Options（Delete Third Curve /
   Create Alternate Fillet）两组；标题栏齿轮只有 **Collapse Dialog**、**Close**。
   旁边的 **Relax Dimensions / Relax Relations / Sketch Checking / Options** 属于
   草图 Solve 功能区命令，不是本对话框的一部分（截图里它们出现在对话框下方的
   功能区里）。
3. **Radius HUD**：数值框默认空白，圆角用上一次的半径或默认 5 mm。数值框选中后
   直接键入并按 Enter；NX 的编辑框 Ctrl+A 不可靠，双击选中数值再输入才替换。
4. **两曲线圆角**：点击第一条曲线（高亮），点击第二条曲线后状态栏变为
   `Place fillet or browse over a curve for 3-curve fillet`，移动鼠标预览圆弧，
   再点击放置；命令保持运行。两条被选曲线用两种高亮色区分。
5. **互补**：放置阶段 Page Up / Page Down 切换互补解；**Create Alternate Fillet**
   打开时直接用互补解预览。
6. **三曲线圆角**：选两条曲线后把鼠标移到第三条曲线上，出现三曲线预览与派生的
   Radius；点击第三条曲线即创建。**Delete Third Curve** 打开时第三条曲线被删除，
   只留下相切圆弧与另外两条曲线；关闭时第三条曲线保留。
7. **拖过曲线**：在视口里按住左键拖过一条曲线的同时扫过另一条（例如拖过矩形的
   一个角），NX 直接在扫过的角上创建圆角；半径取当前 Radius。
8. **Untrim**：输入曲线不做修剪，圆角弧按当前半径添加；**Trim** 则裁剪输入曲线。
9. **放置校验**：半径极大时 NX 会弹 `Fillet` 错误框 `Unable to solve fillet`；该框
   比迷你对话框宽（>=220 px），`SketchFilletDialog` 用宽度区分两者。
10. **关闭**：标题栏 X 或 Esc 结束命令；Esc 在齿轮菜单打开时会同时关掉命令，所以
    菜单用点击标题栏来收起。

## 截图与离线测试

- 实机截图与手册：`nx-fillet-*`（见工作区的 sketch-fillet-manual，release tag `nx`）。
- 离线测试：`tests/test_sketch_fillet.py`（8 项：常量、开关像素读取、选择/放置序列、
  Page Up/Down、API 暴露）。`python -m unittest tests.test_sketch_fillet`。
