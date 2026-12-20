# Dell Inspiron M4040 3D打印散热架数据表
整理 2026-12-20，来源见文末

**当前只推进 A 双斜带。** [绿色总装 STEP](review/M4040-A-green.step) · [橙绿对比](docs/A-stripes.png) · [绕线细节](docs/A-cable.png) · [橙色总装 STEP](review/M4040-A-20deg.step) · [装配树与净距](review/README.md) · [A 饰板 STEP](panel-fit/display.step) · [B、C、D 归档](archive/BCD/README.md)

![总装 STEP 正反面](docs/A-review.png)

[展示面 495 胶粘试配包](panel-fit/README.md)含 A1 mini 分件 STL 和两种接头试片。背面无螺钉。[胶台近照](docs/panel-bond.png) · [背面拼装](docs/panel-joints.png)。托架和电源仓仍在总装审查阶段。

当前选用 [3 号拱形底座与双开窗饰板](docs/compact.md)。电源仓竖放，俯视时与红色机盖平行。[正反面](docs/compact.png) · [三档俯视图](docs/parallel.png) · [底座对比](docs/footprint.png) · [几何与静力估算](concepts/compact_check.py)。当前为概念模型，未完成实机试配。

## 已确认（官方规格）
- 整机：342.0 (宽) × 244.0 (深) × 31.52–34.68 mm (厚，前薄后厚楔形)
- 重量：戴尔列出含 6 芯电池可配置至低于 2.20 kg，具体重量随配置变化。换盘后的本机重量待称。
- CPU：AMD E1-1200，TDP 18W，主动散热必须
- 接口：RJ45百兆、VGA、HDMI、USB2.0×3、音频进/出、3合1读卡器、电源口
- 光驱：12.7mm SATA托盘式（可改硬盘托架）
- 电池：6芯，约214×57×20mm，后部
- 型号：Regulatory P22G，与14-N4050/3420同模具

## 接口布局
- 左侧：安全锁孔、网口、VGA、HDMI、USB×1
- 右侧：音频出、音频入、光驱、USB×2。电源口在转轴后缘，光驱侧朝下时从上部水平插拔，见[戴尔接口图](https://dl.dell.com/manuals/all-products/esuprt_laptop/esuprt_inspiron_laptop/inspiron-14-amd-m4040_setup%20guide_no-no.pdf#page=2)

## 热分布（iFixit N4050拆机图，同模具）
- 本机触摸观察：左 Ctrl 周边较大范围发热。当前竖放方向下对应展示面右上区域，该区整块开窗。热区边界、底壳温度和具体热源尚未测定。
- 风扇：左后角，出风口在左侧后部
- CPU散热片：中左部，单铜管连到左后风扇
- 热区：左后四分之一最热；内存中部次之
- 硬盘：左前；光驱占右半（发热低）；无线网卡右前
- 老机硅脂易干（案例50°C→换脂30-40°C），建议清灰换脂

## 摆放与设计（用户2026-12-20确认）
- 竖立摆放，左侧（网口边）朝上，风扇出风朝上，烟囱效应
- 原定槽宽 38–40 mm 作为合盖参考。微开时按主机右侧实际承托截面定宽，另留屏幕活动空间。托条避开接口，顶部接口保持畅通
- 左后底部重点镂空，左侧后部不围挡
- 电源适配器用侧仓收纳（不加高底座：重心低、热量分离），侧仓放后侧，仓体开散热孔，内藏绕线槽，网线顶部出线留弯折半径
- 材料PETG优于PLA，壁厚≥3mm，承重2.2kg
- 待实测：底部进风口和脚垫边界、右侧承托区与接口位置、铰链到屏幕前缘距离、90 W 适配器带线占用空间

## 来源
- Dell官方规格: https://dl.dell.com/manuals/all-products/esuprt_laptop/esuprt_inspiron_laptop/inspiron-14-3420_reference%20guide_en-us.pdf
- iFixit拆机: https://www.ifixit.com/Guide/Dell+Inspiron+N4050+Teardown/112103
- E1-1200 TDP: https://www.notebookcheck.net/AMD-E-Series-E1-1200-Notebook-Processor.73569.0.html

## 后续改造预留（2026-12-20）
- SATA直连：光驱位12.7mm托架装2.5寸盘（9.5mm西数盘），替代USB硬盘盒，避开桥接芯片SMART误报（197=65534疑似误报）；架子右侧（光驱边朝下）托条避开光驱托架弹出/拆卸路径
- 主盘位：2.5寸SATA SSD（现有120GB）
- 接口扩展：USB2.0×3有限，侧仓预留USB Hub位；百兆网口瓶颈，预留USB千兆网卡位（USB2.0上限约480Mbps，仍优于百兆）；HDMI/VGA顶部出线
- 侧仓同时收纳：电源适配器、USB Hub/网卡、线缆，各仓散热孔
- 妹妹审核时一并检查改造预留是否被架子结构挡住

## 实拍补充（2026-12-20）
- 机身红色，竖立靠墙，左侧朝上：顶部依次可见USB、HDMI、VGA、网口（已插网线）、大面积出风栅格在左侧后部
- 底面：大进风栅格在电池仓旁（左后风扇区），另有一处小栅格在中部；椭圆形脚垫在四角附近；电池仓锁扣在后部
- 电源适配器：Dell DA90PE1-00（PA-3E，DP/N 0WK890），90W，19.5V/4.62A，圆口7.4x5.0mm，扁平长方体，AC线可拆（品字口），DC线带磁环；实测外廓 70 × 160 × 23.5 mm，电脑端预留水平伸出 55 mm，固定线至接头弯处约 174 cm。上游接头自然垂下时离地约 20 cm。当前仓内净截面 73.5 × 27.5 mm，顶部开放
- V形打开：屏幕与机身微开15-25°，架子V形槽+铰链避让+底座加宽防倒
- 电源键与状态灯需留手指位/观察位

## 打印机约束（拓竹 Bambu Lab A1 mini）
- 成型体积 180x180x180mm，单件任一维度不得超过180mm，底座长边需分段拼接（燕尾/螺丝连接）
- 喷嘴0.4mm不锈钢，线材1.75mm，热端最高300C，热床最高80C，开放式机身无封箱
- 推荐材料PETG（耐热优于PLA，开放机身可打）；ABS/ASA/PC/PA不建议
- 壁厚>=3mm（0.4喷嘴约7道墙），悬垂<=45度尽量免支撑，桥接跨度控制
- 切片软件Bambu Studio，导出3MF/STL均可

## 后续项目：风扇噪声调控
- 内置麦克风为单模拟麦（IDT 92HD87B1），无阵列降噪，拾音质量一般
- 后期计划用麦克风/温度反馈调控风扇噪声，架子设计需预留：麦克风孔不被遮挡、风扇出风口可加导流/消音结构、侧仓预留USB麦克风或传感器空间
