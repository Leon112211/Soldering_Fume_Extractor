# Twin80 Dual 焊接吸烟器

双 80 mm 风扇、侧抽式滤芯和折叠脚架，可选桌面蜂窝后板或三种方向的外排罩。

**[v0.1.0-alpha.1 试装说明](../docs/releases/v0.1.0-alpha.1.md)** · [下载预发布附件](https://github.com/Leon112211/Soldering_Fume_Extractor/releases) · [设计、装配与核验](../mechanical/Twin80-Dual/README.md)

![Twin80 整机配色预览](../mechanical/Twin80-Dual/Finishes.png)

## 开始试装

1. 按带框滤芯的总厚度选择 [T20](../STL_Total/20mm/) 或 [T30](../STL_Total/30mm/)，先读所选目录中的打印说明。两版的 01、02、05、06、10 和侧口密封圈需配套。
2. 下载 [Preview.html](../mechanical/Twin80-Dual/Preview.html) 后用浏览器离线打开。在「更多」中检查上壳右壁斜面和下壳内侧补强。单机选 11 个 STL，共 17 件，后板只选一种。
3. 先核对排盘、脚本和支撑。已保存的 T20 工程第 25、28 盘右出罩曾越界，结束脚本曾报 T65535。3 mm 海绵压合、磁吸和螺丝锁紧均待试装。尚未实印或实测烟雾捕集效果。

## 工程目录

- [Twin80-Dual](../mechanical/Twin80-Dual/) 包含当前两套模型、[建模源码](../mechanical/Twin80-Dual/Source/)、刀线、装配说明及核验记录。按其中的本地重建说明操作。Twin80-Astra-Flex 是重建输入，不能直接混用其打印件。
- [打印件导出工具](../tools/export_print_set.py) 从校验通过的双规格工程刷新 STL_Total。运行前先保存对导出文件的人工修改。
- [原理图](../sch/Schematic1/P1.esch2) · [PCB](../pcb/PCB1.epcb2) · [面板](../panel/Panel1.epan2)。旧版机械目录和仓库根部的历史采购表仅供追溯。Dual 采购数据以对应预发布附件 BOM.xlsx 为准。
