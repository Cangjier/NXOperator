# 用 NXOperator 在 NX/Designcenter 里做制动盘

这一轮把 NXOperator 用到更复杂的汽车零件上：一个带帽部和中心毂的通风制动盘。全部几何仍然只通过
Designcenter 2606 的真实界面完成，没有 NXOpen、没有 journal、没有后台批处理。每一步的对话框、
布尔选项和特征树都留在截图里。

最终 NX 特征树（Part Navigator）：

`Cylinder (1)` → `Cylinder (2)` → `Cylinder (3)` → `Cylinder (4)` → `Cylinder (5)` →
`Sketch (6)` → `Extrude (7)` → `Pattern Feature [Circular] (8)` →
`Sketch (9)` → `Extrude (10)` → `Pattern Feature [Circular] (11)`。

![最终模型与特征树](steps-brake-rotor/22-final-model.png)

最终参数（mm）：

| 特征 | 参数 | 作用 |
| --- | --- | --- |
| Cylinder (1) | Ø300 × 28，原点、+Z，新建体 | 盘体 |
| Cylinder (2) | Ø220 × 62，原点、+Z，Unite | 帽部（占 Z=0..62） |
| Cylinder (3) | Ø200 × 28，起点 Z=28，Subtract | 帽内腔（占 Z=28..56） |
| Cylinder (4) | Ø80 × 62，原点、+Z，Unite | 中心毂 |
| Cylinder (5) | Ø70 × 62，原点、+Z，Subtract | 中心通孔 |
| Sketch (6) | XY，圆心 (132, 0)，Ø8 | 排气孔 |
| Extrude (7) | Start 0 / End 28，Subtract | 单个排气孔 |
| Pattern Feature (8) | Circular，10 个，Pitch Angle 36°，轴 +Z，点 (0,0,0) | 10 个排气孔 |
| Sketch (9) | XY，圆心 (88, 0)，Ø14 | 螺栓孔 |
| Extrude (10) | Start 55 / End 62，Subtract | 单个螺栓孔（只穿透 6 mm 顶板） |
| Pattern Feature (11) | Circular，5 个，Pitch Angle 72°，轴 +Z，点 (0,0,0) | 5 个螺栓孔 |

由此形成的截面：Ø70 中心孔；Ø80 中心毂；帽内腔 Ø200 从 Z=28 到 56，留下 6 mm 顶板；
盘体 Ø300 从 Z=0 到 28；Ø14 螺栓孔在 R88 上只切穿顶板，Ø8 排气孔在 R132 上切穿 28 mm 盘体。

## 环境

- Windows 11，桌面 1832×1026
- Designcenter 2606，Model 模板，单位 mm
- Python 3.12，仓库根目录直接 `python -m nxoperator ...`
- 截图是完整桌面捕获；NX 对话框在不同宽度下会变高、变位置，因此代码先用 OCR 找到
  `Diameter` / `Height` 等标签，再按标签位置定位输入框。

## 操作步骤

### 1. 新建零件

File → New → **Model** 模板，文件名 `brake_rotor_ui.prt`，目录为 `ai-cad/data/nx`。
注意先选模板再改文件名：选模板会把 Name 重置为 `model1.prt`。

![新建零件](steps-brake-rotor/01-new-part.png)

### 2. 盘体：Ø300 × 28

Ctrl+Space 搜 `Cylinder`，Diameter=**300**、Height=**28**，Specify Point 仍用 WCS 原点，
Boolean=**None**（新体）。

![盘体圆柱](steps-brake-rotor/02-disc-cylinder.png)

![盘体实体](steps-brake-rotor/03-disc-solid.png)

### 3. 帽部：Ø220 × 62，Unite

第二个圆柱的起点和盘体一样在 Z=0，而不是把 Ø220×34 放在 Z=28。原因：NX 对两个只沿平面
相贴的实体做 Unite 时曾报 `Tool body completely outside target body`（盘体顶面和圆柱底面仅
共面、没有体积重叠）。把圆柱做成整高 62 后它与盘体有 28 mm 的体积重叠，Unite 稳定，而结果
与“盘体上再立 34 mm 帽部”完全相同。

![帽部圆柱](steps-brake-rotor/04-hat-cylinder.png)

![帽部实体](steps-brake-rotor/05-hat-solid.png)

### 4. 帽内腔：Ø200 × 28，Z=28 起，Subtract

Specify Point 用 WCS (0,0,28)，Diameter=**200**、Height=**28**，Boolean=**Subtract**。
内腔从 Z=28 切到 Z=56，帽顶 Z=56..62 留下 6 mm 顶板。

![帽内腔圆柱](steps-brake-rotor/06-cavity-cylinder.png)

> 设计修正：最初内腔做成 Ø190（R=95），R88 上的 Ø14 螺栓孔外缘正好到 R=95，和帽内腔壁
> 相切——NX 能建，但这是零间隙的几何退化。把内腔改为 **Ø200** 后螺栓孔外缘 R=95 与腔壁
> R=100 留出 5 mm 材料，最终模型与 AICad 对照版都采用 Ø200。下面 07–11 的截图拍摄时内腔
> 仍为 Ø190，之后通过 `Edit Parameters` 改成了 Ø200；最终特征树和 22-final-model 是修正
> 后的结果。

![帽内腔切除后的实体](steps-brake-rotor/07-cavity-solid.png)

### 5. 中心毂：Ø80 × 62，Unite

整高 Ø80 圆柱从 Z=0 起，Unite 后填回内腔中心的 Ø80 区域，形成围绕 Ø70 通孔的 5 mm 毂壁。

![中心毂圆柱](steps-brake-rotor/08-hub-cylinder.png)

![中心毂实体](steps-brake-rotor/09-hub-solid.png)

### 6. 中心通孔：Ø70 × 62，Subtract

最后一个同轴圆柱用 Subtract 切出中心通孔。至此实体的外径、内腔、中心和顶部轮廓都已就位。

![中心孔圆柱](steps-brake-rotor/10-bore-cylinder.png)

![中心孔实体](steps-brake-rotor/11-bore-solid.png)

### 7. 排气孔草图：XY 平面上的 Ø8，圆心 (132, 0)

命令搜索执行 `Sketch`，在 Create Sketch 对话框中选 **Top / XY** 平面。进入草图后用
`Circle` 命令，Diameter 填 **8**，Location 的 `...` 打开 Point 对话框，切换到
**Cursor Location** 并输入 WCS (132,0,0)。圆心和直径都由数值对话框确定，不靠鼠标目测。

![排气孔圆](steps-brake-rotor/12-vent-circle-dialog.png)

![排气孔草图特征](steps-brake-rotor/12-vent-sketch.png)

### 8. 排气孔拉伸切除：Start 0 / End 28

执行 `Extrude`，Section 点 Part Navigator 里的 `Sketch (6)`（NX 会把同一草图下的整圈
曲线一起选上），Direction 用默认 +Z，Start Distance=**0**、End Distance=**28**，
Boolean 自动推断为 **Subtract**。

![排气孔拉伸切除](steps-brake-rotor/13-vent-extrude.png)

![单个排气孔](steps-brake-rotor/14-vent-hole-solid.png)

### 9. 排气孔圆周阵列：10 个，36°

`Pattern Feature` 的 Feature 选 `Extrude (7)`，Layout=**Circular**，
Spacing=**Count and Pitch**，Count=**10**，Pitch Angle=**36°**。
Rotation Axis 的 Specify Vector 用矢量按钮再点窗口里的 Z 轴；Specify Point 用 `...`
输入 WCS (0,0,0)。

![排气孔圆周阵列](steps-brake-rotor/15-vent-pattern.png)

![10 个排气孔](steps-brake-rotor/16-vent-pattern-solid.png)

### 10. 螺栓孔草图：XY 平面上的 Ø14，圆心 (88, 0)

再次 `Sketch` → **Top / XY**。`Circle` 的 Diameter=**14**，Point 用 WCS (88,0,0)。
草图再 `Finish`，特征树里生成 `Sketch (9)`。

![螺栓孔圆与直径](steps-brake-rotor/17-bolt-sketch-circle.png)

![螺栓孔草图特征](steps-brake-rotor/18-bolt-sketch.png)

### 11. 螺栓孔拉伸切除：Start 55 / End 62

Section 选 `Sketch (9)`，Start Distance=**55**、End Distance=**62**，Boolean=**Subtract**。
因为顶板是 Z=56..62，孔的有效切除厚度是 6 mm；Start=55 是为了让刀体从内腔里开始，不会
把 Z<55 的盘体多切掉。

![螺栓孔拉伸切除](steps-brake-rotor/19-bolt-extrude.png)

![单个螺栓孔](steps-brake-rotor/20-bolt-hole-solid.png)

### 12. 螺栓孔圆周阵列：5 个，72°

`Pattern Feature` 选 `Extrude (10)`，Layout=Circular，Count=**5**，Pitch Angle=**72°**，
轴 +Z，轴点 WCS (0,0,0)。内腔改成 Ø200 后，5 个孔都落在顶板材料内；外缘 R=95 与内腔
R=100 之间还有 5 mm 材料。

![螺栓孔圆周阵列](steps-brake-rotor/21-bolt-pattern.png)

### 13. 保存与最终效果

Ctrl+S 写回 `ai-cad/data/nx/brake_rotor_ui.prt`。最终特征树 11 条全部通过，画面里可见
中心通孔、5 个螺栓孔与盘环上的 10 个排气孔。

![保存后的最终模型](steps-brake-rotor/22-final-model.png)

## 与 AICad 的对应

AICad 侧由真实页面输入驱动，按同一顺序建立同样的 11 个特征（`data/docs/brake-rotor.json`）：

1. 圆柱 Ø300×28，新建体；
2. 圆柱 Ø220×62，合并；
3. 圆柱 Ø200×28 @ Z=28，切除；
4. 圆柱 Ø80×62，合并；
5. 圆柱 Ø70×62，切除；
6. 草图（XY）精确圆圆心 (132,0)、Ø8；
7. 拉伸切除 Start 0 / End 28；
8. 圆周阵列 10 × 36°，轴 Z，中心 (0,0,0)；
9. 草图（XY）精确圆圆心 (88,0)、Ø14；
10. 拉伸切除 Start 55 / End 62；
11. 圆周阵列 5 × 72°，轴 Z，中心 (0,0,0)。

AICad 的 B-rep 重算体积为 **2275455.558995091 mm³**，与解析体积
`π·150²·28 + π·110²·34 − π·100²·28 + π·40²·28 − π·35²·62 − 5π·7²·6 − 10π·4²·28`
相差不到 1e-8 mm³；这同时也验证了阵列时 `start` 偏移会随阵列一起复制。

## 本轮补上的 NXOperator 能力

实际操作中反复出现两类 OCR 问题：ComboBox / 表单标签被 Windows OCR 拆成
`Boolea n`、`Diameter` 被识别成带图标的文字；对话框每次弹出又可能在不同位置和高度。
这些不再靠复制粘贴坐标解决：

- `find_ocr_line(label, exact=False)`：返回匹配的 OCR 行及其屏幕坐标；比较前把两侧的
  空白全部去掉并折叠大小写，所以 `Boolea n` 与 `Boolean` 能匹配。
- `set_number_field("Diameter", 220, x_offset=197)`：先定位标签，再在标签右侧的数值框
  双击、输入、Enter。NX 的数值输入框用 Ctrl+A 不可靠，双击选中是稳定做法。
- CLI 的 `windows` 等输出增加了 `errors="replace"` 重配置：窗口标题里出现控制台代码页
  编码不了的字符（这次是零宽空格）时，不再让整个命令抛 `UnicodeEncodeError`。

## 已知边界

- 这是 UI 走查记录，不是批量建模 API。坐标、模板名、单位都依赖 Designcenter 2606 的
  当前布局和语言。
- NX 对话框的高度会随展开的 Settings / Boolean 区域变化；截图和 OCR 都只代表当时状态。
- 圆周阵列的 Rotation Axis 是通过矢量按钮后在视口点 WCS Z 轴确定的。在不同视图方向下
  应重新看图，而不是盲点固定屏幕坐标。
- 最初 Ø190 内腔的中间截图仍留在本目录（07–11），它们只用于说明操作顺序；最终参数表和
  最终截图已经标出修正后的 Ø200。
