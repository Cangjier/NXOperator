# 用 NXOperator 在 NX 2606 草图里做 Offset Curve（带对照证据）

这一轮把“草图 → 偏置曲线（Offset Curve）”整条界面流程走了一遍，并把其中
反复用到的操作封装成 `NXOperator` 的草图辅助方法：

| 方法 | 作用 |
| --- | --- |
| `new_part(name, folder=None)` | 开始页 File → New → Model 模板，填 Name/Folder，OK，等 `Designcenter Modeling` |
| `create_sketch(plane="Top")` | Ctrl+Space `Sketch` → 选 Top(XY) 基准面 → OK，等 `Designcenter Sketch` |
| `sketch_rectangle(width, height)` | Rectangle：第一角点落在草图原点，填 Width/Height，Enter，关面板 |
| `sketch_circle(diameter, center=None)` | Circle：点圆心，填 Diameter，Enter，关面板 |
| `sketch_offset_curves(distance, select_box=None)` | Offset Curve：框选草图曲线，填 Distance，确定（默认 Create Dimension 勾选、Copies=1、Extension Cap） |
| `close_panel()` | 关闭停靠的命令面板（Rectangle/Circle 的 Close） |
| `exit_without_saving()` | Alt+F4 → Exit 对话框 `No - Exit`，确认 `ugraf.exe` 退出 |

这些方法把对话框控件按 OCR 标签定位（Width / Height / Diameter / Distance / Close），
视口内的落点相对主窗口矩形记录在 `NXOperator.SKETCH_CALIBRATION`，所以窗口换位置
不影响；换分辨率或界面主题时需要重新标定这几个视口点。每一步失败都会抛异常，
不会把“点偏了”当成成功继续走。

## 环境

- Windows 11，1832×986 桌面（DPI 1），Designcenter 2606，Model 模板，单位 mm
- Python 3.12；在仓库根目录用 `python -m nxoperator ...` 或 `from nxoperator import NXOperator`
- 操作与截图在 `NX.Use.log` 登记（开始 / 结束两条），结束时 `ugraf.exe` 已退出

## 操作步骤

### 1. 新零件 + Top(XY) 草图

```python
from nxoperator import NXOperator

op = NXOperator("Designcenter", record_dir="docs/steps-sketch-offset")
op.new_part("sketch_offset_ui", r"C:\...\tmp\sketch-offset\nx")
op.create_sketch("Top")
```

草图环境是 `Designcenter Sketch`，Home 页的 Curve 组里有 **Offset**（小按钮，
在 Fillet 与 Pattern 之间），图标是同一个带台阶的封闭形状套内外两圈（外青内橙）。

![进入草图](steps-sketch-offset/04-sketch-ready.png)

### 2. 画 80×50 矩形

Rectangle 面板（Location / Size / Settings / Close）先把第一角点放在草图原点
（`05-rectangle-origin.png`），再在 Width=80、Height=50 后 Enter 接受第二角点：

```python
op.sketch_rectangle(80, 50)
```

![矩形 80×50](steps-sketch-offset/06-rectangle-80x50.png)

### 3. 画 Ø40 圆

```python
op.sketch_circle(40)
```

圆心点落在草图 (≈150, 25) 附近，Diameter 填 40 后 Enter。最终草图有 5 条曲线：
矩形 4 条边（自动带 Horizontal/Vertical 与两个尺寸 80、50）+ 1 个圆（Ø40）。

![Ø40 圆](steps-sketch-offset/07-circle-d40.png)

### 4. Offset Curve

```python
op.sketch_offset_curves(8)
```

背后做的事（也就是这一轮实机抓到的 NX 2606 行为）：

1. Ctrl+Space 搜索 `Offset Curve`。对话框停靠在视口左上，标题 **Offset Curve**；
   **Curves to Offset** 组里有 `Select Curve (0)` 拾取行（右侧“选择”与“Add New Set”按钮）、
   `Add New Set` 行和可折叠的 `List`；
   **Offset** 组：`Distance`（默认 5 mm）、`Reverse Direction`（翻转按钮）、
   `Create Dimension`（默认勾选）、`Symmetric Offset`（默认不勾）、
   `Number of Copies`（默认 1）、`Cap Options`（默认 `Extension Cap`）；
   末尾是折叠的 `Chain Continuity and End Constraints` 和 `Settings`；
   底部 `OK / Apply / Cancel`（未选曲线时 OK、Apply 置灰）。
2. 在视口里拉一个横跨矩形和圆的框。选择意图是 **Connected Curves**，
   所以矩形 4 条边被连成一条链，状态栏显示 `5 objects selected`，
   拾取行变成 `Select Curve (5)`。
3. `Distance` 改 8：预览是矩形向外 8 的 96×66 折线轮廓（四角斜接）
   与半径 28 的同心圆；视口里有 `Distance 8` 的悬浮输入条。
4. OK 后在草图里生成 4 条偏置直线 + 1 个偏置圆（共 10 条曲线），
   `Create Dimension` 给出偏置尺寸；状态栏变成
   `Sketch is partially defined with 10 underdefined curve(s)`。

![Offset Curve 默认](steps-sketch-offset/08-offset-dialog.png)

![框选 5 条曲线](steps-sketch-offset/09-offset-selected.png)

![Distance=8 预览](steps-sketch-offset/10-offset-distance8.png)

![应用结果](steps-sketch-offset/11-offset-applied.png)

![应用结果（隐藏关系后）](steps-sketch-offset/12-offset-clean.png)

### 5. 退出（不保存）

```python
op.exit_without_saving()
```

草图里 Alt+F4 先弹 `Exit` 对话框
（"Designcenter is in a condition where it cannot be saved..."），
选 `No - Exit` 丢弃修改；随后确认 `ugraf.exe` 已退出。

![退出提示](steps-sketch-offset/13-exit-no-save.png)

## 观察到的要点（可复用的语义）

- 同一个草图里选择矩形和圆，Connected Curves 把它们分成两条链（4 条线 + 1 个圆），
  一个命令一次生成全部偏置曲线。
- 默认正方向：闭合直线链向外偏移、圆半径增大；`Reverse Direction` 反向。
- 直线链在拐角处斜接（Extension Cap），所以矩形得到的是完整闭合的 96×66 轮廓，
  不是四条互不相连的平行线。
- `Create Dimension` 勾选时偏置是带尺寸的；不勾选只生成曲线。
- 偏置结果是普通的草图曲线与尺寸，之后可编辑、可撤销。

AI-CAD 侧实现与截图对照见 ai-cad 仓库 `docs/evidence/sketch-offset/`。
