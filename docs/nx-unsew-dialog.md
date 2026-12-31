# NX 2606 Unsew（取消缝合）对话框对象

`nxoperator.UnsewDialog` 封装 NX 2606（Designcenter）**Surface → Combine → Unsew**（也可用 Ctrl+Space
命令搜索 `Unsew` 的 Suggested Commands 结果）的完整操作界面。全部动作通过真实鼠标/键盘与 OCR 完成，
不调用 NX SDK。

实机验证环境：NX 2606，1832×1026 英文界面，夹具为 V 形折线拉伸得到的 2 面片体
`nx_unsew_fixture.prt`（Extrude (2)，Sheet 体）。

## 打开

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter Modeling")
dlg = op.open_unsew()            # 没有打开的 Unsew 窗口时用 Ctrl+Space 搜索 Unsew 打开
dlg.tool.option()                # "Face" / "Edge"
dlg.select_at(800, 380)          # 视口拾取一个面，返回 Select Face (n)
dlg.hud.rule()                   # "Tangent Faces"
dlg.footer.apply()               # 生成 Unsew (n)，窗口保持
dlg.footer.ok()                  # 提交并关闭
dlg.footer.cancel()              # 关闭，不提交
```

窗口标题 `Unsew`，停靠在屏幕右上角（322 px 宽）。
- Face 工具、Settings 折叠：高 215 px；Settings 展开：高 278 px。
- Edge 工具没有 Output 行；Settings 展开高 251 px。
- 工具选项、面/边规则、Keep Original、Output 都**跨打开记忆**（NX 会保留上次选择）。
- 标题栏只有 Help（`?`）与 Close（`X`）；没有齿轮 Dialog Options 菜单。

## 对象

### `dlg.tool` — `UnsewTool`

- `option()`：当前 Tool Option，`"Face"` 或 `"Edge"`（由选择行 `Select Face (n)` / `Select Edge (n)` 判定）。
- `options()`：打开 Tool Option 下拉并读取全部条目后关闭：`Face`、`Edge`、`Show Shortcuts`。
- `open_menu()`：返回 `UnsewMenu`（`items`、`choose(name)`）。
- `set_option(name)`：切换 `Face` / `Edge`，已是该值时为空操作。
- `show_shortcuts()`：切换菜单中的 Show Shortcuts 开关。
- 切换 Tool Option 会清空当前选择；同一对话框内来回切换时，视口会同时显示另一工具灰显的规则下拉，
  活动下拉是当前工具规则所在的那个（通过规则名集合区分）。

### `dlg.hud` — `UnsewHud`

- `rule()`：当前活动规则名。
- `rules()`：打开规则下拉、读取全部条目并关闭。
- `open_rule_menu()`：返回 `UnsewRuleMenu`（`items`、`choose(name)`）。
- `set_rule(name)`：切换到指定规则（已是当前规则时为空操作）。

Face 规则（6 项，菜单顺序）：
`Single Face`、`Tangent Faces`（默认）、`Adjacent Faces`、`Feature Faces`、
`Region Faces`、`Tangent Region Faces`。

Edge 规则（5 项，菜单顺序）：
`Single Edge`、`Connected Edges`、`Tangent Edges`（默认）、`Face Edges`、
`Outer Edges of Faces`。

视口 HUD 位于主窗口顶部约 y=232。规则下拉在 Face 工具显示 `Tangent Faces`，
Edge 工具显示 `Tangent Edges`。

### `dlg.settings` — `UnsewSettings`

- `expanded()` / `expand()`：Settings 分组是否展开 / 展开。
- `keep_original()`：读取 Keep Original 复选框（像素检测深色勾，未勾选时白底或浅青底均不误判）。
- `set_keep_original(bool)` / `toggle_keep_original()`：设置并回读。
- `output()`：当前 Output 文本（Face 工具才有），例如 `One Body for Connected Faces`。
  NX 会把值截断成 `One Body for Conn`，OCR 也可能读成 `One Body for Conr`，封装按前缀归一。
- `outputs()`：打开 Output 下拉，返回 `['One Body for Connected Faces', 'One Body for Each Face']`。
- `set_output(name)`：切换 Output 并回读。

Settings 语义（NX 2606 实机验证）：
- **Keep Original** 默认关；勾选后 Unsew 作用于所选体的副本，原片体保留。
  对 2 面片体，Face 单面未勾选 → 2 个 Sheet Body；勾选 → 3 个（原体 + 副本拆成 2 个）。
- **Output**（Face 工具）：
  - `One Body for Connected Faces`（默认）：所选的相连面整体输出为一个体；
  - `One Body for Each Face`：每个所选面各输出一个体。
- Edge 工具下没有 Output 行，只有 Keep Original。

### `dlg.footer` — `UnsewFooter`

- `ok()`：提交并关闭（未选面/边时按钮禁用）。
- `apply()`：提交一个 `Unsew (n)` 模型历史特征，窗口保持打开。
- `cancel()`：关闭窗口，不提交（Apply 后 Cancel 只关窗，已 Apply 的特征保留）。
- 提交后 `Ctrl+Z` 可撤销。

### 对话框级快捷方法

- `option()` / `set_option(name)`
- `count()`：`Select Face (n)` / `Select Edge (n)` 的 n
- `select_at(x, y)`：在视口坐标点击并返回新的计数
- `rule()` / `rules()` / `set_rule(name)`
- `keep_original()` / `set_keep_original(bool)`
- `output()` / `outputs()` / `set_output(name)`
- `ok()` / `apply()` / `cancel()`
- `alert_text()`：读取模态校验弹窗文本；`dismiss_alert()`：点击弹窗 OK。
- `exists()` / `refresh()` / `focus()` / `lines()`

## 实机行为与校验

- Face 模式状态栏：`Select faces to unsew from body`；选中后 `Face selected`。
  选中面在视口橙色高亮，选择行由红色星号变为绿色勾。
- Edge 模式状态栏：`Select edges to split body`；选中后 `Edge selected`。
- Face 模式：默认 `Tangent Faces` 下点 V 形片体的大面 → `Select Face (1)`；Apply → `Unsew (3)`。
  将视图选择过滤器设为 `Sheet Body` 后 Ctrl+A，状态栏对象数由 `1 objects selected` 变为
  `2 objects selected`，证明片体被拆为 2 个 Sheet Body。
- `Adjacent Faces` 规则在 2 面片体上点击一个面，会选中所点击面的相邻面（`Select Face (1)`）。
- `Feature Faces` 规则在 2 面片体（同一个 `Extrude (2)` 特征）上点击一个面，会选中该特征的全部两个面
  （`Select Face (2)`）。
- `Region Faces` / `Tangent Region Faces` 是区域选择规则：点击边界种子面后计数仍为 0，状态栏提示
  `Select boundary faces for region, or press MB2 to finish the region`；按鼠标中键（MB2）完成区域后
  才得到 `Select Face (1)`。封装本身不替调用方按 MB2，可按需用 `op.click(x, y, button="middle")`。
- 切换 Tool Option 后同一对话框内会同时看到另一工具灰显的规则下拉（如 Edge 模式下灰显的
  `Tangent Faces` 与活动的 `Tangent Edges` / 上次记忆的 `Face Edges`）；规则、工具、Keep Original、
  Output 都会被 NX 跨打开记忆。
- Edge 模式：
  - 单条脊边（`Single Edge` / `Tangent Edges`）→ Apply 弹出模态错误
    `The edges do not form a closed loop.`（OK 关闭，不生成特征）。
  - `Face Edges` 规则点击片体的一条边 → `Select Edge (4)`，得到该面的闭合边界环；
    Apply → 生成 `Unsew (3)`，片体拆为 2 个。
  - NX 文档：片体的所选边可以构成闭合环，也可以横跨片体、起止于 laminar 边；实体的边必须闭合。
- OK 与 Apply 在 `Select ... (0)` 时禁用；`Apply` 后窗口保持、选择清空；`Cancel` 关闭；
  `Ctrl+Z` 撤销 `Unsew (n)` 恢复片体。
- 没有 HUD 的 `...` Options 面板（与 Move Edge 等不同）。

## 离线测试

`tests/test_unsew.py`（11 项）覆盖常量、截断 Output 归一、面/边模式读取、规则与工具菜单、
Output 菜单、Keep Original 像素读取、非法参数拒绝和导出。

## 实机冒烟摘要

`unsew-manual/evidence/nxoperator-smoke.txt` 记录：Face 模式 `Tangent Faces` 选 1 面 → Apply →
`Unsew (3)` → Cancel → Ctrl+Z；Edge 模式 `Single Edge` 选 1 边 → Apply → 模态错误
`The edges do not form a closed loop.` → `dismiss_alert()` → `Face Edges` 选 4 边 → Apply →
`Unsew (3)` → Ctrl+Z；最后恢复默认 Face / Tangent Faces / Keep Original off /
One Body for Connected Faces。
