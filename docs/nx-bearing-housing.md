# 用 NXOperator 在 NX/Designcenter 里做法兰轴承座

这份文档记录一次**完全通过界面**完成的建模过程。每一步都是真实的鼠标、键盘、截图与对话框操作；没有使用 NXOpen，也没有运行 NX journal。

模型：一块 290×60×16 的底板，在坐标原点立起带法兰的台阶轴承凸台，最后切出贯穿通孔。最终 NX 特征树为：

`Sketch (1)` → `Extrude (2)` → `Cylinder (3)` → `Cylinder (5)` → `Cylinder (6)` → `Cylinder (7)`。

![最终模型与特征树](steps/10-final-model.png)

## 环境

- Windows 11，桌面 1832×1026
- Designcenter 2606，模板 Model，单位 mm
- Python 3.12，`NXOperator` 以 `python -m` 或安装后的控制台脚本运行
- 截图分辨率为 NX 窗口裁剪图（约 1794×1004）

## 操作步骤

### 1. 新建一块空白零件

在 NX 的 File 菜单点 **New**，选择 **Model** 模板，把文件名设为 `bearing_housing_ui.prt`，目录指向当前项目的 `data/nx`。点 OK。

![新建零件](steps/01-new-part.png)

对应的 NXOperator 动作：

```python
op.click(76, 78)               # File
op.click(88, 109)              # New...
new = op.wait_for_window("New", exact=True, timeout=15)
new.focus()
op.click(200, 583)             # Name
op.chord("home"); op.chord("shift+end"); op.chord("delete")
op.type_text("bearing_housing_ui")
op.click(799, 762)             # OK
```

### 2. 在 XY 平面新建草图

点主页上的 **Sketch**。Create Sketch 对话框出现后选择 **Top / XY** 基准平面，再点 OK 进入草图。

![选择草图平面](steps/02-sketch-plane.png)

### 3. 画矩形并标尺寸

点 **Rectangle**，沿草图坐标轴在原点附近画一个直角矩形。然后用 **Rapid Dimension** 选左右两条竖边的中点，放置水平尺寸；再双击尺寸文字把值改到目标尺寸。这里最终底板轮廓为 **290×60**，左下角固定在草图原点。

![底板草图与尺寸](steps/03-base-sketch-dimensions.png)

> 备注：NX 的 Rapid Dimension 里选择对象时要按实际情况点边中点或两个端点；只点角点可能会被识别成相邻边。尺寸值确认后，用 **Finish** 结束草图。

### 4. 拉伸底板

点 **Extrude**。在 Section 激活时点草图轮廓上的一条边，NX 会自动串起整圈共 4 条曲线；在 Direction 下拉里接受推断方向，把 End Distance 改为 **16 mm**，点 OK。

![拉伸 16 mm](steps/04-extrude-dialog.png)

结果是一块 290×60×16 的矩形底板：

![底板实体](steps/05-base-solid.png)

### 5. 凸台：Ø72 × 56，合并

用命令搜索（Ctrl+Space）执行 **Cylinder**。在 Cylinder 对话框里：

- **先设置 Specify Point**：点 Specify Point 右侧的 `...`，在 Point 对话框把方法从
  **Inferred Point** 改为 **Cursor Location**，在 WCS 里输入 **XC=0、YC=0、ZC=16**，点 OK。
- Axis：接受 +Z 方向（绿色对勾）
- Diameter：**72**
- Height：**56**
- Boolean：**Unite**
- Select Body：底板

点 OK 后，圆柱从底板顶面 Z=16 开始，到 Z=72。

![凸台圆柱对话框](steps/06-boss-cylinder.png)

Point 对话框里必须把 Inferred Point 改为坐标输入方式；否则即使改了 XC/YC/ZC，NX 仍可能用推断点
（通常就是 WCS 原点）。这一步对应的截图如下：

![Cylinder 的 Specify Point 设为 WCS (0, 0, 16)](steps/06-boss-point-wcs.png)

> **Cylinder 的语义是「从 Specify Point 沿轴向量（这里是 +Z）起始」，不是「从底面涨出来」。**
> 创建时 NX 默认把 Specify Point 放在 WCS 原点；如果直接填 Diameter=72、Height=56，会得到
> Z=0..56 的凸台，而不是 Z=16..72。后续把圆柱合并到已有实体顶面时，必须显式改这个点。

### 6. 法兰：Ø100 × 24，合并

再次执行 **Cylinder**：

- Diameter：**100**
- Height：**24**
- Boolean：**Unite**

同样以坐标原点为基准、+Z 方向。法兰与底板/凸台合并，在底部形成一圈外伸法兰。

![法兰圆柱](steps/07-flange-cylinder.png)

### 7. 上台阶：Ø60 × 84，合并

再添加一层同轴圆柱体：

- Diameter：**60**
- Height：**84**
- Boolean：**Unite**

这里仍然从 WCS 原点 Z=0 起，圆柱实际占 Z=0..84。由于 Ø72 凸台只到 Z=72，合并后真正露出的
新台阶是 Z=72..84；它在视觉上接在凸台上方，但对话框里的 Height 仍要填 84（而不是 12）。

![上台阶圆柱](steps/08-step-cylinder.png)

> 注意：合并一个实心圆柱会把之前已经存在的中心孔填实，所以通孔应当放在所有同轴合并**之后**再切。

### 8. 最终通孔：Ø44 × 84，减去

最后再加一个同轴圆柱体：

- Diameter：**44**
- Height：**84**
- Boolean：**Subtract**
- Select Body：当前合并后的实体

点 OK，得到贯穿底板、法兰、凸台与上台阶的 Ø44 通孔（Z=0..84）。

![最终通孔](steps/09-bore-cylinder.png)

### 9. 保存

使用 `Ctrl+S` 保存 `bearing_housing_ui.prt`。最终对话框都已关闭，特征树干净，没有未确认的预览对象。

![保存后的最终模型](steps/10-final-model.png)

## 操作中值得记录的细节

1. **对话框坐标**：NX 对话框是可见界面的一部分，按钮位置会因窗口大小和当前页面变化。`NXOperator` 的做法是先截图，再决定点哪里；命令行中的固定坐标只对应当前截图环境。
2. **命令搜索**：`invoke_search_command("Cylinder")` 会先让搜索框获得焦点并清空旧文本，再输入命令名，最后点搜索结果弹窗里的第一行。搜索弹窗是独立顶层窗口，位置由它自己的矩形计算，而不是写死全屏坐标。
3. **布尔下拉**：点击下拉后，用 `Up` / `Down` 再 `Enter` 选择条目；直接按像素点行时，一行只有十几像素高，容易点到下一项。
4. **删除中间特征**：本次操作早期曾创建过一枚 Ø44×72 的初始孔，之后合并法兰/台阶会把孔口的一部分填实。为了让最终特征树与配套的 `ai-cad` 模型一一对应，最后选中该初始孔特征并删除，再回到最后一个特征。删除后，后面的特征仍可重算；通孔由最后的 Ø44×84 减法完成。
5. **所有截图来自 NX 窗口本身**，未做合成或重绘；图中显示的坐标、直径、高度与下拉选项都是操作当时的真实值。
6. **这次发现并修正的坐标坑**：Cylinder 的 Specify Point 是「圆柱起点」，不是「底面自动贴合」。
   第一次搭建时 Point 仍是 Inferred Point，截图虽然显示 Height=56，但凸台实际在 Z=0..56，比 AICad
   的 Z=16..72 低了 16 mm。后来在 Cylinder 编辑里把 Point 改成 Cursor Location、ZC=16，重新计算，
   最终模型才与 AICad 一致。

## 与 ai-cad 的对应

`ai-cad` 中的 `data/docs/bearing-arm.json` 使用与上面完全相同的几何顺序：

1. 草图矩形 290×60
2. 拉伸 16
3. 圆柱 Ø72×56，合并
4. 圆柱 Ø100×24，合并
5. 圆柱 Ø60×84，合并
6. 圆柱 Ø44×84，减去

对应的 AICad 页面截图、体积与对比图见 `ai-cad` 仓库的 `docs/evidence/`。

## 已知边界

- NX 的 **点**对话框默认是 Inferred Point。若需要明确的 X/Y/Z 坐标，需要在对话框中切换点的构造方式；本次同轴特征直接使用坐标系原点。
- 截图和 OCR 都依赖当前屏幕布局。不同 DPI、语言和 NX 主题下，坐标与识别结果需要重新验证。
- 这是一份可执行界面的记录，不是“无界面批处理”。没有 NXOpen 的替代实现。
