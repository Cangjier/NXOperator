# NX 2606 Emboss（压花）对话框对象

入口：Modeling → Home → Base → More → Detail Feature → **Emboss**，或 Ctrl+Space
搜索 **Emboss**（同时有 Emboss Body、Offset Emboss 两个不同命令）。

```python
from nxoperator import NXOperator

op = NXOperator()
emboss = op.open_emboss()
emboss.section.select_at(1112, 692)      # 点击截面圆轮廓；不要点圆内部（会按“平面面”创建草图）
emboss.face.select_at(700, 450)
emboss.end_cap.geometry.set("Embossed Faces")
emboss.end_cap.location.set("Offset")
emboss.end_cap.distance.set(5)
emboss.draft.draft.set("From End Cap")
emboss.draft.angle.set(5)
emboss.draft.method.set("Isocline Draft")
emboss.settings.convexity.set("Mixed")
emboss.ok()
```

所有动作都是可见的鼠标/键盘输入 + OCR，不调用 NX SDK。

## 观察到的界面（NX 2606，1832×1026，右侧 322 px 停靠窗口）

### 分组与字段

| 分组 | 行 / 可选项 |
| --- | --- |
| Section | `Select Curve (n)`（必填）；右侧两个选择意图图标；HUD 曲线规则 `Single Curve` / `Connected Curves` / `Tangent Curves` / `Feature Curves` / `Face Edges` / `Sheet Edges` / `Region Boundary Curves` / `Curves in Group` / `Infer Curves` |
| Face to Emboss | `Select Face (n)`（必填）；HUD 面规则 `Single Face` / `Tangent Faces` / `Feature Faces` / `Body Faces` / `Region Faces` |
| Emboss Direction | `Specify Direction` 行：`...` 矢量对话框、闪电推断、下拉；Vector 对话框 Type：`Inferred Vector` / `Two Points` / `At Angle to XC` / `Curve/Axis Vector` / `On Curve Vector` / `Face/Plane Normal` / `XC-axis` / `YC-axis` / `ZC-axis` / `-XC-axis` / `-YC-axis` / `-ZC-axis`；控件还有 `Objects to Define Vector`、`Select Object (n)`、`Vector Orientation`、`Reverse Direction`、OK / Cancel |
| End Cap | Geometry：`Plane of Section`（默认）/ `Embossed Faces` / `Datum Plane` / `Selected Faces`；Embossed Faces 显示 Location（`Offset` / `Translate`）与 Distance（默认 5 mm）；Datum Plane 显示 `Select Plane (n)` + Location `In Place`；Selected Faces 显示 `Select Face (n)` + Location `In Place`；Translate 显示 `Translation Direction` |
| Draft | Draft：`From End Cap`（默认）/ `From Embossed Faces` / `From Selected Face` / `From Selected Datum` / `From Section` / `None`；`Specify Draw Direction` 矢量行；`Angle 1`（或 `Draft Angle`，默认 5.000000°）及值菜单；`List`（每行一个角度集合）；`Set All to Same Value`；`Draft Method`：`Isocline Draft` / `True Draft` / `Surface Draft` |
| Free Edge Trimming | `Free Edge Vector`：`Draw Direction`（默认）/ `Normal to Surface` / `User Defined`；User Defined 后出现 `Specify Direction` 矢量行 |
| Settings | `Convexity`：`Mixed`（默认）/ `Convex Pad` / `Concave Pocket`；`Approximate Offset Surface`（仅 Offset 时出现）；`Tolerance`（默认 0.010 mm） |
| 底部 | `Preview`（默认勾选）、`Show Result`、`OK` / `Apply` / `Cancel` |
| 标题栏 | 齿轮菜单：`Emboss (Less)`、`Emboss (More)`、`Hide Collapsed Groups`、`Save Favorite`、`Save Favorite As...`、`Collapse Dialog`、`Reset`、`Help`；undo（圆箭头）、`?`、`X` |

### 关键交互

- 选中曲线/面后行首显示绿色勾。`Select Face (n)` 可多选；`Select Curve (n)` 可多选。
- 值字段（Distance、Angle）支持直接输入、双击编辑和右侧值菜单
  `Measure... / Formula... / f(x) Function... / Extended Text... / Reference / 最近值 / Make Constant`。
- 截面、面、端盖与 Convexity 必须自洽。默认 `Plane of Section` + 截面在目标面上 + 打开 Draft
  会让预览无效，右下角 **Alerts** 显示：
  `The relative position of section, end cap and target are incorrect for the specified emboss convexity and sidewall direction.`
  改为 `Embossed Faces` + Offset（本手册使用 5 mm）即可。
- **Section 选择状态下的平面面点击会进入面内草图**。自动选择曲线时应点击轮廓线上（圆边缘）而不是圆心。
- `OK` 创建后命令关闭；`Apply` 创建后命令保持打开可继续创建；`Cancel` 不创建待定特征。
- `Reset` 恢复默认值并清空当前选择；`Collapse Dialog` 折叠为标题栏；`Show Result` 显示结果。

## 对象 API

- `op.open_emboss(timeout=20, via_ribbon=False)` → `EmbossDialog`
- `EmbossDialog`: `open()`、`refresh()`、`focus()`、`lines()`、`find()`、`group(name)`、
  `groups_state()`、`ensure_groups()`、`values()`、`alerts_text()`、`status_text()`、
  `ok()`、`apply()`、`cancel()`、`close()`、`reset()`、`collapse()`、`expand()`、
  `set_end_cap_geometry/location/distance()`、`set_draft()`、`set_draft_angle()`、
  `set_draft_method()`、`set_free_edge_vector()`、`set_convexity()`、
  `set_tolerance()`、`set_preview()`、`show_result()`。
- 子对象：`section` / `face`（`EmbossSelection`: `count()`、`activate()`、
  `select_at(x, y)`、`clear()`）、`direction` / `draft.direction` / `free_edge.user_defined`
  （`EmbossVectorRow`: `vector_dialog()`、`infer()`、`open_menu()`、`choose()`）、
  `end_cap`（`geometry`/`location`/`distance`/`datum_plane`/`faces`）、
  `draft`（`draft`/`direction`/`angle`/`set_all_same`/`method`/`face`/`datum`）、
  `free_edge`（`vector`/`user_defined`）、`settings`（`convexity`/`approximate`/`tolerance`）、
  `preview`、`footer`、`dialog_options`、`hud`。
- `EmbossChoice`：下拉值对象（`value()`、`open_menu()`、`options()`、`set()`），值为右侧唯一文本；
  `EmbossValue`：数值对象（`value()`、`set()`、`value_menu()`）；
  `EmbossCheck`：Preview / Set All to Same Value / Approximate Offset Surface。
- 菜单：`EmbossMenu`（`items`、`choose()`、`close()`）。
- `EmbossVectorDialog`：`vector_type`（Type 下拉）、`select_object`、`reverse`、`ok()`、`cancel()`。

## 已知限制

- NX 2606 的 OCR 偶尔把 `Draft` 读成 `Dra` / `Drat`，分组标题做了别名/前缀匹配；窗口内有悬停提示时会遮挡标题，
  `read_lines` 会先把指针移开并重试。
- 对话框的状态保存在 NX 进程内：同一 NX 会话再次打开 Emboss 会沿用上次选项，可用 `reset()` 恢复默认。
- 在 Section 选择状态下点击目标平面面会新建草图（NX 行为）；选择截面时请点击曲线本体。
