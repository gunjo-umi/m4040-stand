# Dell Inspiron M4040 3D打印散热架数据表
整理 2026-12-20，来源见文末

## 已确认（官方规格）
- 整机：342.0 (宽) × 244.0 (深) × 31.52–34.68 mm (厚，前薄后厚楔形)
- 重量：含6芯电池 <2.20 kg（约2.14kg）；已换SSD实际更轻
- CPU：AMD E1-1200，TDP 18W，主动散热必须
- 接口：RJ45百兆、VGA、HDMI、USB2.0×3、音频进/出、3合1读卡器、电源口
- 光驱：12.7mm SATA托盘式（可改硬盘托架）
- 电池：6芯，约214×57×20mm，后部
- 型号：Regulatory P22G，与14-N4050/3420同模具

## 接口布局
- 左侧：安全锁孔、网口、VGA、HDMI、USB×1
- 右侧：音频出、音频入、光驱、USB×2、电源口（右后）

## 热分布（iFixit N4050拆机图，同模具）
- 风扇：左后角，出风口在左侧后部
- CPU散热片：中左部，单铜管连到左后风扇
- 热区：左后四分之一最热；内存中部次之
- 硬盘：左前；光驱占右半（发热低）；无线网卡右前
- 老机硅脂易干（案例50°C→换脂30-40°C），建议清灰换脂

## 摆放与设计（用户2026-12-20确认）
- 竖立摆放，左侧（网口边）朝上，风扇出风朝上，烟囱效应
- 竖立槽宽38-40mm，底部托条避开右侧电源口，左侧顶部不遮挡接口
- 左后底部重点镂空，左侧后部不围挡
- 电源适配器用侧仓收纳（不加高底座：重心低、热量分离），侧仓放后侧，仓体开散热孔，内藏绕线槽，网线顶部出线留弯折半径
- 材料PETG优于PLA，壁厚≥3mm，承重2.2kg
- 待实测：底部进风口/脚垫位置、适配器尺寸（65W或90W）、打印机热床尺寸

## 来源
- Dell官方规格: https://dl.dell.com/manuals/all-products/esuprt_laptop/esuprt_inspiron_laptop/inspiron-14-3420_reference%20guide_en-us.pdf
- iFixit拆机: https://www.ifixit.com/Guide/Dell+Inspiron+N4050+Teardown/112103
- E1-1200 TDP: https://www.notebookcheck.net/AMD-E-Series-E1-1200-Notebook-Processor.73569.0.html
