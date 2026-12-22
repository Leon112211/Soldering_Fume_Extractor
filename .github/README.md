# Twin80 Dual 焊接吸烟器

**[下载 3D 交互预览（HTML）](https://github.com/Leon112211/Soldering_Fume_Extractor/releases/download/v0.1.0-alpha.1/Twin80-Dual-v0.1.0-alpha.1-Preview.html)**　·　**[Alpha 1 发布页与全部附件](https://github.com/Leon112211/Soldering_Fume_Extractor/releases/tag/v0.1.0-alpha.1)**　·　[设计与装配说明](../mechanical/Twin80-Dual/README.md)

双 80 mm 风扇共用一个调速旋钮，滤芯从右侧抽出。折叠脚架可收进机底，磁吸后板可换成后出、上出或右出外排罩。

![Twin80 Dual 瓷白桌面版，正面进风口、三键控制面板与右侧滤芯抽屉](../docs/images/twin80-dual-t20.png)

*整机渲染图来自 [T20 桌面版模型](../mechanical/Twin80-Dual/20mm/GLB/Desktop-A.glb)，采用原厂瓷白配色、8 mm 飞边和蜂窝后板。另见[五套配色对照](../mechanical/Twin80-Dual/Finishes.png)。*

下载上方 HTML 后，用支持 WebGL 的浏览器在本地打开即可离线操作。切换 20 / 30 mm 查看两种滤芯，点「抽拉」查看换芯行程，在「更多」中查看上壳斜面与下壳补强。

> **v0.1.0-alpha.1 是硬件设计预发布。** 当前仅完成模型与部分切片核验，尚未实印或做整机测试。风量、压降、漏风、烟雾捕集和过滤效果均未验证。

## 选择打印包

按 200 × 90 mm 带框滤芯的成品总厚度（含活性炭层）选一套。每包有 23 个 STL、打印说明、用量清单和 1∶1 SVG 刀线。

| 滤芯总厚 | 下载 | 查看零件 |
| --- | --- | --- |
| 20 mm | [T20 打印包](https://github.com/Leon112211/Soldering_Fume_Extractor/releases/download/v0.1.0-alpha.1/Twin80-Dual-v0.1.0-alpha.1-T20-Print.zip) | [T20 目录](../STL_Total/20mm/) |
| 30 mm | [T30 打印包](https://github.com/Leon112211/Soldering_Fume_Extractor/releases/download/v0.1.0-alpha.1/Twin80-Dual-v0.1.0-alpha.1-T30-Print.zip) | [T30 目录](../STL_Total/30mm/) |

单机选 11 个 STL，共 17 件。01、02、05、06、10 和侧口 EVA 必须同版。后板只选一种，桌面版用 15，外排版从 16–27 中选一件，另配 A10 密封垫并独立支撑软管。

- **切片前**　发布页的 P2S 3MF 只适用 T20。第 25、28 盘的右出罩曾摆放越界，结束脚本曾报 `T65535`。请逐盘检查边界、支撑和脚本，重新切片。T30 请用对应 STL 排盘。
- **试装前**　T20 的 3 mm 海绵需压入单侧 0.70 mm 间隙。试压、抽拉并检查磁铁保持力，另用[试孔件](../mechanical/Twin80-Dual/Pilot.stl)核对螺丝锁紧。详见 [Alpha 1 试装说明](../docs/releases/v0.1.0-alpha.1.md)。

## PCB1 主板与接线

[PCB1](../pcb/PCB1.epcb2) 的板框为 **78 × 48 mm**，采用 12 V 直流输入。U2（TLC555CDR）产生调速信号，两只风扇共用 PWM。

![嘉立创 EDA 原生 PCB1 元件面 3D 预览，右侧为 FAN1、FAN2，下沿为按键、调速和灯带接口](../docs/images/pcb1-jlceda-3d.png)

上图由嘉立创 EDA 专业版 4.1.128 直接从 Alpha 1 的 `Board1 / PCB1` 导出。蓝色为预览显示色，工程中的板色设置为黑色。另见 [PCB 顶层与板框尺寸](../docs/images/pcb1-jlceda-layout.png) · [2D 预览原图](../docs/images/pcb1-jlceda-2d.png) · [原理图](../sch/Schematic1/P1.esch2)。

| 图中位置 | 位号 | 用途 |
| --- | --- | --- |
| 左上 | U1 | 12 V 直流电源座 |
| 右侧，从上到下 | CN1、CN2 | 风扇 1、风扇 2，两个接口的 FG 脚均悬空 |
| 下沿，从左到右 | H1、H2、H5、H3、H4 | 总电源键、风扇键、B50K 调速电位器、照明键、COB 灯带 |

**接线提醒**　按原理图，关闭 H2 只拉低 PWM，风扇仍通电。关闭 H1 后，`12V_PRE` 仍带电。灯带负极接 H4 的 2 脚（`COB_RET`），勿接 GND。核对实物针序，勿将风扇 PWM 控制线直接接到 12 V。

[嘉立创 EDA 工程](../Soldering%20Fume%20Extractor.eprj3) · [面板](../panel/Panel1.epan2) · [风扇与 COB 参数](../风扇与COB灯带参数.md) · [Alpha 1 采购 BOM](https://github.com/Leon112211/Soldering_Fume_Extractor/releases/download/v0.1.0-alpha.1/Twin80-Dual-v0.1.0-alpha.1-BOM.xlsx)

## 重建与旧版资料

- [Twin80-Dual 机械工程](../mechanical/Twin80-Dual/)包含两版模型、[建模源码](../mechanical/Twin80-Dual/Source/)、刀线和核验记录。Twin80-Astra-Flex 仅作重建输入，勿混用其打印件。运行[打印件导出工具](../tools/export_print_set.py)前请先保存对导出文件的手工修改。
- [F9 折叠底座](../mechanical/Twin80-F9/README.md)、[早期 v1.0](https://github.com/Leon112211/Soldering_Fume_Extractor/releases/tag/v1.0) 和根目录的旧采购表仅供追溯。Dual 选料请用上方 Alpha 1 采购表。
