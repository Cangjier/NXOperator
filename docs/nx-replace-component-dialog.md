# NX 2606 Replace Component（替换组件）面板对象

`nxoperator.replace_component.ReplaceComponentDialog` 把 NX 2606 **Assemblies > Components > More > Replace Component**（也可 `Ctrl+Space` 搜索 `Replace Component`）的右侧停靠面板完整封装为对象。全部操作走真实界面（OCR + 鼠标/键盘），不调用 NX SDK。

```python
from nxoperator import NXOperator

op = NXOperator()                       # 目标窗口 Designcenter
dlg = op.open_replace_component()       # 已打开则复用，否则 Ctrl+Space 打开
dlg.select_component(850, 550)          # Select Component (1)
dlg.add_component(1100, 700)            # 再加一个 → Select Component (2)
dlg.deselect_component(850, 550)        # Shift+click 取消一个
dlg.select_part("nx_ac_cap.prt")        # Loaded Parts 行
dlg.settings.expand()
dlg.settings.maintain_relationships.checked()
dlg.settings.replace_all_occurrences.enable()
dlg.settings.component_properties.expand()
cp = dlg.settings.component_properties
cp.name_option.set_mode("Original")
cp.component_name.set("CAP-01")
cp.reference_set.set_mode("MODEL")
cp.layer_option.set_mode("Work")
dlg.footer.ok()                         # OK / Apply / Cancel
```

## 入口与窗口

| 项 | 说明 |
| --- | --- |
| 入口 | **Assemblies > Components > More > Replace Component**；或 `Ctrl+Space` 搜索 `Replace Component` |
| 窗口 | 停靠右侧，标题 `Replace Component`；默认高 824 px（展开 Settings 后 912 px，展开 Component Properties 后 978 px） |
| 标题栏 | 只有 `?`（Help）和 `X`（关闭），没有齿轮菜单、收藏或 Reset |
| 底部按钮 | `OK` / `Apply` / `Cancel` |
| 提示 | 状态栏：`Select components to replace`、`Select replacement part`、`selected - total N` / `total N` |

## 对象结构与字段

### `dlg.component_to_replace`（`ComponentSelection`）

- `Select Component (n)` 视口选择器；`count()` 返回 `n`。
- `select_at(x, y)`：先激活行，再在 (x, y) 点选组件；`add_component(x, y)` / `attach(x, y)`：加到已有选择；`deselect_at(x, y)`：真实 Shift+click 取消一个；`clear()`：Cancel 后重新打开（没有可用的“全部清除”按钮）。
- 空视口点击会清除选择并可能退出命令；按 `Esc` 会关闭整个面板。

### `dlg.replacement_part`（`ReplacementPart`）

| 对象 | 说明 |
| --- | --- |
| `selection` / `count()` | `Select Part (n)` |
| `loaded_parts.rows()` | Loaded Parts 列表文件名（`File Name` / `Description` 两列） |
| `loaded_parts.select(name)` | 点击 Loaded Parts 行；选择替换件后可能弹出 `Replacement part is not a version of component to replace.` |
| `unloaded_parts.rows()` / `select(name)` | Unloaded Parts 列表。`Browse` 的文件进入这里；点击该行后按 `Enter`（或点 OK）用该行替换 |
| `search.set(text)` / `.clear()` / `.text()` | Loaded Parts 的 Search 过滤（子串、不区分大小写）；过滤掉当前选中行会清空 `Select Part` |
| `view_style`（`TrimChoice`） | `View Style` 菜单：`Medium` / `Tile` / `Small` / `Extra Small` / `List` / `Show Shortcuts`；切换视图会清空 `Select Part` |
| `browse()` → `PartNameDialog` | 点击 `Browse` 文件夹图标打开 NX `Part Name` 文件对话框；`set_filename(path)` / `ok()` / `cancel()` |
| `browse_to(path)` | Browse + 填路径 + OK；返回后 `dlg.unloaded_parts.rows()` 包含该文件名 |

`PartNameDialog` 的 `filename()` 读取文件名输入框；`set_filename()` 用 Home/Shift+End/Delete 清空后键入完整路径。

### `dlg.settings`（`ReplaceSettings`）

- `expand()` / `collapse()` / `expanded()`。
- `maintain_relationships`（`ReplaceCheck`）：**Maintain Relationships**，默认勾选。
- `replace_all_occurrences`（`ReplaceCheck`）：**Replace All Occurrences in Assembly**，默认未勾选。勾选且被替换组件出现多次时，NX 浮窗提示 `Component to replace is used at 2 places in current assembly`；实测 OK 后所有同部件实例都被替换。
- `component_properties`（`ComponentProperties`）：折叠的 **Component Properties** 组。

`ReplaceCheck.checked()` 采样复选框左侧的深青色勾选像素（并识别 OCR 的 `☑`），避免把标签文字或浅色焦点填充误判为勾选；`toggle()` 点击标签切换。

### `dlg.settings.component_properties`（`ComponentProperties`）

| 控件 | 对象 | 取值 |
| --- | --- | --- |
| `Name Option` | `name_option`（`TrimChoice`） | `Maintain` / `Original` / `As Specified`（默认 `As Specified`） |
| `Component Name` | `component_name`（`ComponentNameField`，`value()` / `set(text)` / `exists()`） | 默认替换件名大写，如 `NX_AC_CAP`；`Name Option = Original` 时该行消失；切换替换件会把名称重置为新替换件的默认名 |
| `Reference Set` | `reference_set`（`TrimChoice`） | `Maintain` / `MODEL` / `Entire Part` / `Empty`（默认 `Maintain`） |
| `Layer Option` | `layer_option`（`TrimChoice`） | `Maintain` / `Original` / `Work` / `As Specified`（默认 `Maintain`） |

`values()` 返回展开状态与各字段当前文本。

### `dlg.footer`（`ReplaceFooter`）

`ok()` 提交并关闭面板；`apply()` 提交且面板保持打开（实测组件被替换、`Select Part` 清空、面板仍打开）；`cancel()` 关闭面板，不提交本次更改。

### 提示与告警

- `status()` / `prompt()` / `selection_total()`：读底部状态栏。
- `alert_text()`：读右下角浮动的 `Alert Dialog` 文本（不关闭）；`close_alerts()` 点关闭。
- 已观察告警：
  - `Replacement part is not a version of component to replace.`（用了非同一版本系列的替换件仍允许继续）
  - `Component to replace is used at 2 places in current assembly`
- 实测：`Apply` 后再 `Cancel` 不撤销已 Apply 的替换；`OK` 关闭面板并保留替换结果；用未加载替换件需先 `Browse`，在 Unloaded Parts 单击后按 `Enter` 或点 `OK`。

## 已知边界

- 面板宽度 / 高度随 Settings、Component Properties 展开变化，行位置会移动；本封装全部按 OCR 标签定位，不依赖固定 y 坐标。
- 选择是累加的：连续点选会变为 `Select Component (2)`…；取消一个用 Shift+click，取消全部用 `clear()`（Cancel + 重开）。
- `*` 表示文档已修改；实测 `Apply`/`OK` 后装配导航器把 `nx_ac_base` 实例替换为目标部件（例如 `nx_ac_cap x 3`）。
