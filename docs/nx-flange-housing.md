# 用 NXOperator 在 NX/Designcenter 里做法兰轴承座（带吊耳）

这一轮把 NXOperator 用在更偏向箱体/座体的机械零件上：一个带侧向吊耳的法兰轴承座。
全部几何仍然只通过 Designcenter 2606 的真实界面完成，没有 NXOpen、没有 journal、没有后台批处理。
每一步的对话框、布尔选项和特征树都留在截图里。

最终 NX 特征树（Part Navigator，共 15 条）：

`Cylinder (1)` → `Cylinder (2)` → `Sketch (3)` → `Extrude (4)` →
`Cylinder (5)` → `Cylinder (6)` → `Cylinder (7)` … `Cylinder (14)` → `Block (15)`。

![最终模型与特征树](steps-flange-housing/18-final-model.png)

最终参数（mm）：

| 特征 | 参数 | 作用 |
| --- | --- | --- |
| Cylinder (1) | Ø240 × 20，原点 +Z，New | 法兰盘 |
| Cylinder (2) | Ø140 × 90，原点 +Z，Unite | 筒体 |
| Sketch (3) | Front/XZ 草图，Rectangle 两角点 (105,40) / (60,60) | 吊耳轮廓（X=60..105，Z=40..60） |
| Extrude (4) | Section = Sketch (3)，Start −6 / End 6，Unite | 吊耳，45×12×20 |
| Cylinder (5) | Ø80 × 90，原点 +Z，Subtract | 通孔 |
| Cylinder (6) | Ø100 × 20，起点 WCS (0,0,70)，Subtract | 轴承座沉孔（Z=70..90） |
| Cylinder (7) | Ø18 × 20，起点 (100,0,0)，Subtract | 螺栓孔 1 |
| Cylinder (8) | Ø18 × 20，起点 (70.710678,70.710678,0)，Subtract | 螺栓孔 2 |
| Cylinder (9) | Ø18 × 20，起点 (0,100,0)，Subtract | 螺栓孔 3 |
| Cylinder (10) | Ø18 × 20，起点 (−70.710678,70.710678,0)，Subtract | 螺栓孔 4 |
| Cylinder (11) | Ø18 × 20，起点 (−100,0,0)，Subtract | 螺栓孔 5 |
| Cylinder (12) | Ø18 × 20，起点 (−70.710678,−70.710678,0)，Subtract | 螺栓孔 6 |
| Cylinder (13) | Ø18 × 20，起点 (0,−100,0)，Subtract | 螺栓孔 7 |
| Cylinder (14) | Ø18 × 20，起点 (70.710678,−70.710678,0)，Subtract | 螺栓孔 8 |
| Block (15) | Origin and Edge Lengths，起点 (−8,38,0)，Length(XC)=16、Width(YC)=8、Height(ZC)=90，Subtract | 键槽（宽 16、深 6、通长） |

工程顺序：**吊耳在通孔之前建立**。吊耳矩形 X=60..105、Z=40..60 中 X=60..70 落在 Ø140 筒体
内部（与筒体重叠 10 mm），并集后与筒体连成一体；先做吊耳、后做 Ø80 通孔，通孔会切掉任何
跨过孔中心的部分，最终孔内没有残留。8 个螺栓孔在 R100 上按 45° 均布，每个孔单独用一个
Cylinder 基本体（不是阵列），与 AICad 侧的 8 个基本体特征一一对应。

## 环境

- Windows 11，桌面 1832×1026
- Designcenter 2606，Model 模板，单位 mm
- Python 3.12，仓库根目录直接 `python -m nxoperator ...`
- 截图是完整桌面捕获；NX 对话框在不同宽度下会变高、变位置，因此代码先用 OCR 找到
  `Diameter` / `Height` 等标签，再按标签位置定位输入框。

## 操作步骤

### 1. 新建零件

File → New → **Model** 模板，文件名 `flange_housing_ui.prt`，目录为 `ai-cad/data/nx`。
注意先选模板再改文件名：选模板会把 Name 重置为 `model1.prt`；NX 的文本框不认 Ctrl+A，
需要 Home / Shift+End / Delete 清空后再输入。

![新建零件](steps-flange-housing/01-new-part.png)

### 2. 法兰盘：Ø240 × 20

Ctrl+Space 搜 `Cylinder`，Diameter=**240**、Height=**20**，Specify Point 用 **Cursor Location**
输入 WCS (0,0,0)，Boolean=**None**（新体）。

![法兰盘圆柱](steps-flange-housing/02-flange-cylinder.png)

![法兰盘实体](steps-flange-housing/03-flange-solid.png)

### 3. 筒体：Ø140 × 90，Unite

第二个圆柱 Diameter=**140**、Height=**90**，Specify Point 仍为 WCS 原点，Boolean=**Unite**，
然后选中可见的实体。

![筒体圆柱](steps-flange-housing/04-barrel-cylinder.png)

![筒体实体](steps-flange-housing/05-barrel-solid.png)

### 4. 吊耳草图：Front/XZ 平面上的矩形

命令搜索 `Sketch`，在 Create Sketch 对话框中选中 **Front** 平面（视口里竖直的绿色基准面）。
进入草图后执行 `Rectangle`，Location 的 `...` 打开 Point 对话框，切到 Cursor Location：
第一个角点 WCS **(105,0,40)**，第二个角点 WCS **(60,0,60)**。两个角点确定了轴对齐矩形：
矩形落在全局 X=60..105、Z=40..60；两个角点只是对角线两端，输入顺序不影响矩形范围。

![吊耳草图矩形](steps-flange-housing/07-lug-sketch.png)

### 5. 吊耳拉伸：Start −6 / End 6，Unite

执行 `Extrude`，Section 选 Part Navigator 里的 `Sketch (3)`，Direction 用默认草图法向。
Limits 的 Start Distance=**−6**、End Distance=**6**，Boolean=**Unite**。
草图法向是 Y 向，因此吊耳在 Y 向从 −6 到 6，正好 12 mm 厚；X=60..70 的部分与筒体合并。

![吊耳拉伸](steps-flange-housing/08-lug-extrude.png)

### 6. 通孔：Ø80 × 90，Subtract

第三个同轴圆柱 Diameter=**80**、Height=**90**，起点 WCS 原点，Boolean=**Subtract**。

![通孔圆柱](steps-flange-housing/10-bore-cylinder.png)

![通孔实体](steps-flange-housing/11-bore-solid.png)

### 7. 轴承座沉孔：Ø100 × 20 @ Z=70，Subtract

Diameter=**100**、Height=**20**，Specify Point 用 WCS **(0,0,70)**，Boolean=**Subtract**。
沉孔从 Z=70 切到 90，正好在筒体顶面形成深 20 的轴承座孔。

![沉孔圆柱](steps-flange-housing/12-counterbore-cylinder.png)

![沉孔实体](steps-flange-housing/13-counterbore-solid.png)

### 8. 8 个螺栓孔：Ø18 × 20 @ R100，Subtract

对 θ = 0°, 45°, …, 315° 的 8 个位置，重复 `Cylinder`：Diameter=**18**、Height=**20**，
Specify Point 为 WCS **(100cosθ, 100sinθ, 0)**，Boolean=**Subtract**。8 个孔的圆心分别是
(100,0)、(70.710678,70.710678)、(0,100)、(−70.710678,70.710678)、(−100,0)、
(−70.710678,−70.710678)、(0,−100)、(70.710678,−70.710678)。

Boolean 选成 Subtract 后 NX 2606 会自动把唯一实体放进 `Select Body (1)`；这时**不要再点击视口**
去“补选”目标体——`Specify Vector` / `Specify Point` 提示仍可能处于激活状态，那一下点击会被 NX
当成重新指定轴向或点，孔就会跑到别的方向上去（这正是 issue #181 里“特征树 15 条全绿、8 个孔只
落 1 个”的原因）。8 个孔完成后立刻切到 **Top** 视图核对 R100 上是否有 8 个孔（Ctrl+Alt+T 是
Top 视图快捷键，Ctrl+Alt+F 是 Front）；修正后的核对图是
`19-top-view-check.png`（可见 R100 上 8 个孔和 +Y 方向键槽）。Front 视图 `20-front-view.png`
用于核对吊耳与沉孔/通孔轮廓。

![Top 视图核对 8 个螺栓孔](steps-flange-housing/19-top-view-check.png)

![Front 视图核对吊耳与孔](steps-flange-housing/20-front-view.png)

![螺栓孔圆柱](steps-flange-housing/14-bolt-hole-cylinder.png)

![8 个螺栓孔](steps-flange-housing/15-eight-bolt-holes.png)

### 9. 键槽：Block 16×8×90，Subtract

Ctrl+Space 搜 `Block`（不是 `Box`：`Box` 命中的是 3D Box Selection）。类型保持
**Origin and Edge Lengths**，Origin 的 `...` 用 WCS **(−8,38,0)**，Length (XC)=**16**、
Width (YC)=**8**、Height (ZC)=**90**，Boolean=**Subtract**，选中实体。Blocks 沿 +XC/+YC/+ZC
延伸，因此盒体占据 X=−8..8、Y=38..46、Z=0..90；在 Ø80 通孔（r≤40）之外的 Y=40..46 深度
形成深 6、宽 16 的键槽。Z=70..90 的盒体整体落在 Ø100 沉孔空腔内，不会切到沉孔壁。

![键槽 Block](steps-flange-housing/16-keyway-block.png)

### 10. 保存与最终效果

Ctrl+S 写回 `ai-cad/data/nx/flange_housing_ui.prt`，Ctrl+F 适配视图。最终特征树 15 条全部通过，
画面里可见法兰盘 8 个螺栓孔、通孔与沉孔、筒体侧面的吊耳和孔内的键槽。

![保存后的最终模型](steps-flange-housing/18-final-model.png)

## 与 AICad 的对应

AICad 侧由真实页面输入驱动，按同一顺序建立同样的 15 个特征
（`data/docs/flange-housing-ui.json` / `flange-housing.json`）：

1. 圆柱 Ø240×20，新建体；
2. 圆柱 Ø140×90，并；
3. 草图（XZ）精确矩形 (60,40)-(105,60)；
4. 拉伸 Start −6 / 距离 12，并；
5. 圆柱 Ø80×90，差（通孔）；
6. 圆柱 Ø100×20 @ Z=70，差（沉孔）；
7. 8 个圆柱 Ø18×20 @ R100，差；
8. 盒体 16×8×90 @ (−8,38,0)，差（键槽）。

AICad 的 B-rep 重算体积为 **1434092.023125766 mm³**，与解析体积
`π·120²·20 + π·70²·70 + 吊耳增量 − π·40²·90 − π·(50²−40²)·20 − 8·π·9²·20 − 键槽`
相差 1.4e-9 mm³；`scripts/verify-flange-housing.mjs` 同时验证了两份文档的 15 条特征、
水密实体与体积。完整的 NX↔AICad 对照见 `ai-cad/docs/evidence/nx-aicad-flange-housing.md`。

## 本轮在界面上确认的 NXOperator 使用细节

- **Rectangle 的两个角点**：和 Line 不同，Rectangle 的 `...` 是依次给 **两个** 角点；两个角点都
  用 Point 对话框的 Cursor Location 输入后，矩形自动生成，不需要再填 Width/Height。
- **草图的 Front 平面**：Create Sketch 里点竖直的绿色 `Front` 基准面标签即可选中；
  Point 对话框的坐标是 WCS，输入 (105,0,40) 即全局 (105,0,40)。
- **Extrude 的 Section**：在 Part Navigator 里点选 `Sketch (3)` 行会把整个草图作为截面；
  Start/End 是两个 Distance 字段（OCR 会给出两行 `Distance`，按顺序取第 0/1 个）。
- **布尔下拉框**：Boolean 的 Unite 行若在展开列表里点击不准，可以用键盘在该下拉框里
  Home / Up / Down 后再 Enter；但列表行位置随对话框是否展开而变化，仍以截图 + OCR 复核为准。
- **Block 的 `...`**：Origin 的 `...` 打开的 Point 对话框与 Cylinder 的相同，使用
  Cursor Location + WCS XYZ；Block 的三个字段标签是 `Length (XC)` / `Width (YC)` /
  `Height (ZC)`，不是 Cylinder 的 Diameter/Height。
- **弹窗**：新装的 NX 会在第一次点 `...` 时弹 `Dialog Cue Tooltips`，问是否关闭提示；
  先选 Yes 关掉，否则会挡住后续对话框的 OK 点击。
- **编辑已有草图的副作用**：草图改完后 NX 会弹 `Edit Sketch` 询问是否重新映射依赖截面，
  选择 No 让它自动更新；随后视口会进入 `Work in Progress`，等它消失再保存。
- **`Box` 不是基本体**：命令搜索 `Box` 会命中 `3D Box Selection`，基本体要用 `Block`。

## 复核修正（issue #181）

上一版交付的 `ai-cad/data/nx/flange_housing_ui.prt` 特征树是 15 条全绿，但复核发现 8 个 Ø18
螺栓孔只有约 315° 的一个真正切开了法兰。重新打开 .prt 检查后确认原因是 **Specify Vector
被视口点击改掉**：创建 Cylinder 时先把 Diameter/Height 和 Specify Point 填好，再选
Boolean=Subtract；NX 已经自动把唯一实体放进 `Select Body (1)`，但走查脚本随后又点击了一遍
视口想“选目标体”。此时 `Specify Vector` 行仍是活动提示，点击落在实体表面上，NX 把该面的
推断向量当成了圆柱轴向，于是 7 个孔没有沿 +Z 切穿法兰。特征仍然创建成功、树上仍是绿色对勾，
所以仅看特征树发现不了问题。

修正分两步：

1. `nxoperator/operator.py` 的 `set_wcs_point()` 不再用固定像素点开 Point 下拉菜单的第二行
   （实测第二行是 `Inferred Point`），而是对弹出的方法列表做 OCR，找到并点击
   `Cursor Location` 那一行，再确认对话框标题/方法文本已经切换；XC/YC/ZC 按 Cursor Location
   的字段行输入（本次另用截图回读确认了 XC/YC/ZC 为 (−8,38,0)）。
2. 走查辅助脚本在 Boolean 选完后不再点击视口（NX 2606 会自动选中唯一实体）；需要时可先
   用 OCR 确认 `Select Body (1)`，但绝不在 `Specify Vector` / `Specify Point` 行仍活动时用
   视口点击去“补选”。8 个孔完成后用 Top 视图核对数量，再继续键槽和保存。

用修正后的流程重新从空白 part 建了 15 条特征：Top 视图 `19-top-view-check.png` 里 R100 上
8 个孔全部可见，+Y 键槽、+X 吊耳、Ø80 通孔和 Ø100×20 沉孔都在；`18-final-model.png` 与两份
对比图已用新 part 重拍。AICad 侧的界面搭建文档与校验数值（体积 1434092.023125766 mm³、15/15
特征、1 个水密体）保持不变。
