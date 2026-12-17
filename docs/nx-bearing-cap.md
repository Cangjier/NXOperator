# 用 NXOperator 在 NX/Designcenter 里做带加强筋轴承端盖

这一轮继续用 NXOperator 在 **Designcenter 2606 的真实界面** 上做机械零件：一个带两根轴向加强筋、
带沉孔轴承孔、8 个螺栓孔和一根油孔的轴承端盖。全部几何只在 NX 界面中完成，没有 NXOpen、没有
journal、没有后台批处理。最终 Part Navigator 共 16 条特征：

`Cylinder (1)` → `Cylinder (2)` → `Cylinder (3)` → `Block (7)` → `Block (8)` →
`Cylinder (9)` → `Cylinder (10)` → `Cylinder (11)` … `Cylinder (18)` → `Cylinder (19)`。

编号有空洞（Block 7/8、Cylinder 9..19）：走查中两次 Block 的布尔目标没有填上，删掉重建后
NX 继续沿用新的全局序号；最终这 16 条都在，实体只有一个。

![最终模型](steps-bearing-cap/21-final-fit.png)

最终参数（mm）：

| 特征 | 参数 | 作用 |
| --- | --- | --- |
| Cylinder (1) | Ø200×16，起点 WCS (0,0,0)，Boolean None | 法兰盘 |
| Cylinder (2) | Ø160×14，起点 (0,0,10)，Unite | 止口（Z=10..24，与法兰重叠 6 mm） |
| Cylinder (3) | Ø110×46，起点 (0,0,10)，Unite | 轴承凸台（Z=10..56） |
| Block (7) | Origin (45,−6,10)，Length(XC)=37、Width(YC)=12、Height(ZC)=26，Unite | +X 加强筋 |
| Block (8) | Origin (−6,45,10)，Length(XC)=12、Width(YC)=37、Height(ZC)=26，Unite | +Y 加强筋 |
| Cylinder (9) | Ø62×56，起点 (0,0,0)，Subtract | 轴承通孔 |
| Cylinder (10) | Ø80×18，起点 (0,0,38)，Subtract | 轴承座沉孔 |
| Cylinder (11)–(18) | Ø10×16，起点 (90cosθ, 90sinθ, 0)，θ=0°..315° 每 45°，Subtract | 8 个螺栓孔 |
| Cylinder (19) | Ø10×36，起点 (70,0,0)，Subtract | 油孔（穿过加强筋、止口和法兰） |

顺序是：三级圆柱 → 两根加强筋 → 轴承通孔/沉孔 → 8 个螺栓孔 → 油孔。加强筋先做、油孔最后做，
油孔才不会被后续实体回填；加强筋止于 R82，离 R90 螺栓孔圆周（孔边 R85）还有 3 mm。

## 环境

- Windows 11，桌面 1832×1026；Designcenter 2606，Model 模板，单位 mm
- 新建 part 名 `bearing_cap_ui.prt`，目录 `ai-cad/data/nx`
- Python 3.12，在 `NXOperator` 仓库根目录 `python -m nxoperator ...`
- 截图是整屏；对话框用 OCR 找标签（`Diameter`、`Height`、`Specify Point`、`Length (XC)` 等），
  再定位输入框。NX 的 Block 对话框 OCR 会把 `Length (XC)` 读成 `Length 〔 XC)`，还会把标题
  `Origin and Edge Lengths` 里的 Length 也识别出来，所以定位 `Length` 要取第二次出现。

## 操作步骤

### 1. 新建零件

File → New → Model，文件名 `bearing_cap_ui`，目录 `ai-cad/data/nx`，OK。

![新建零件](steps-bearing-cap/01-new-part.png)

### 2. 法兰盘：Ø200×16

Ctrl+Space 搜 `Cylinder`，Diameter=200、Height=16，Specify Point 用
**Cursor Location** 输入 WCS (0,0,0)，Boolean=**None**。

![法兰盘对话框](steps-bearing-cap/02-flange-cylinder.png)

![法兰盘实体](steps-bearing-cap/03-flange-solid.png)

### 3. 止口：Ø160×14 at Z=10，Unite

Diameter=160、Height=14，Specify Point 用 WCS (0,0,10)，Boolean=**Unite**。
这个圆柱从 Z=10 做到 24，与 0..16 的法兰重叠 6 mm；这样比从 Z=16 起、只在平面上相贴更稳。

![止口圆柱](steps-bearing-cap/04-spigot-cylinder.png)

![止口实体](steps-bearing-cap/05-spigot-solid.png)

### 4. 轴承凸台：Ø110×46 at Z=10，Unite

Diameter=110、Height=46，起点 (0,0,10)，Boolean=**Unite**。凸台顶面到 Z=56。

![凸台圆柱](steps-bearing-cap/06-boss-cylinder.png)

![凸台实体](steps-bearing-cap/07-boss-solid.png)

### 5. 两根加强筋：Block（Origin and Edge Lengths），Unite

先做 +X 加强筋。Ctrl+Space 搜 `Block`：

- Origin：点 Specify Point 行右侧的 `…` 打开 Point 对话框，方法切到 **Cursor Location**，
  输入 WCS (45,−6,10)；
- Length (XC)=**37**、Width (YC)=**12**、Height (ZC)=**26**；
- Boolean=**Unite**。NX 2606 不会自动把唯一实体放进 Unite 的目标；需要点一下
  `Select Body` 行右侧的实体按钮（或在编辑时点它）让 `Select Body (1)` 出现，再点 OK。

![Block 对话框](steps-bearing-cap/08-rib-block.png)

再做 +Y 加强筋：Origin (−6,45,10)，Length (XC)=**12**、Width (YC)=**37**、Height (ZC)=**26**，
Boolean=**Unite**，同样确认 `Select Body (1)`。

![第二根加强筋 Block](steps-bearing-cap/09-rib2-block.png)

![两根加强筋后的实体](steps-bearing-cap/10-two-ribs-solid.png)

### 6. 轴承通孔：Ø62×56 at Z=0，Subtract

Cylinder，Diameter=62、Height=56、起点 (0,0,0)，Boolean=**Subtract**。

![轴承通孔圆柱](steps-bearing-cap/11-bore-cylinder.png)

![轴承通孔实体](steps-bearing-cap/12-bore-solid.png)

### 7. 轴承座沉孔：Ø80×18 at Z=38，Subtract

Cylinder，Diameter=80、Height=18、起点 (0,0,38)，Boolean=**Subtract**。
它从 Z=38 切到 56，在凸台顶面形成沉孔。

![沉孔圆柱](steps-bearing-cap/13-counterbore-cylinder.png)

![沉孔实体](steps-bearing-cap/14-bore-counterbore-solid.png)

### 8. 8 个螺栓孔：Ø10×16，R90，每 45°

θ=0°,45°,…,315°，每个位置一个 Cylinder：Diameter=10、Height=16、
起点 WCS (90cosθ, 90sinθ, 0)，Boolean=**Subtract**。

![第一个螺栓孔](steps-bearing-cap/15-bolt-hole-cylinder.png)

![第八个螺栓孔](steps-bearing-cap/16-bolt-hole-8-cylinder.png)

![8 个螺栓孔后的实体](steps-bearing-cap/17-eight-bolt-holes.png)

### 9. 油孔：Ø10×36 at (70,0)，Subtract

Cylinder，Diameter=10、Height=36、起点 WCS (70,0,0)，Boolean=**Subtract**。
它穿过 +X 加强筋、Ø160 止口和法兰，终点 Z=36；孔完全落在 Ø160 止口内，且不碰 Ø110 凸台。

![油孔圆柱](steps-bearing-cap/18-oil-hole-cylinder.png)

### 10. 保存与最终核对

Ctrl+S 写回 `ai-cad/data/nx/bearing_cap_ui.prt`。最终 Part Navigator 有 16 条特征，
实体上一个 Ø62 通孔、Ø80×18 沉孔、8 个 Ø10 螺栓孔、一个在 +X 筋上的 Ø10 油孔和两根加强筋。

![保存后](steps-bearing-cap/20-saved.png)

![最终模型](steps-bearing-cap/21-final-fit.png)

## 与 AICad 的对应

AICad 侧的真实页面输入由 `ai-cad/scripts/bearing-cap-ui-build.mjs` 完成，16 条特征与上表逐项对应；
几何校验见 `ai-cad/scripts/verify-bearing-cap.mjs`，对比图在 `ai-cad/docs/evidence/`：

- `nx-aicad-bearing-cap-final-model-compare.png`
- `nx-aicad-bearing-cap-final-ui-compare.png`
- `nx-aicad-bearing-cap-steps-ui-compare.png`
- 逐项说明 `nx-aicad-bearing-cap.md`

## 本轮在 NX 界面里确认到的两件事

1. **Block 的布尔目标**：Block 新建对话框里把 Boolean 改成 Unite 后，`Select Body` 仍是 (0)；
   点击它右侧的实体按钮（不是点视图里的实体，那个位置当时属于 Origin 的指定点提示，会把点改掉）
   才会把唯一实体填成 `Select Body (1)`。
2. **NX 2606 的 Hole 命令**：Hole 的 Specify Point 会进入另一个内嵌的 `Sketch Point` 任务，
   直接在面上点会先落一个点；要精确坐标得在 `Sketch Point` 对话框里点 `…` 打开点构造器，
   输入 WCS，再 Close、Finish。Hole 对话框里的 Depth Limit=Through Body 在换点后有时会回到
   Value，需要在点确认后再设一次。它最终仍然是一条 `Hole (n)` 特征（点草图被吸收，不出现在
   树里）。本轮主模型为与 AICad 的 16 条步骤一致仍用 Cylinder 切孔；Hole 的能力已放入
   内核/界面并由 `verify-bearing-cap.mjs` 覆盖。
