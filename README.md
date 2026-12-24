# Dell Inspiron M4040 3D打印散热架数据表
整理 2026-12-20，来源见文末

**当前版 A2 绿色小箭头，20° 固定角，已实机在用（背板胶固定，旷量待优化）。** [总装 STEP](A2-mini/M4040-A2-mini.step) · [分盘与装配](A2-mini/README.md) · [A1 mini 七盘](A2-mini/plates/) · [材料表](A2-mini/BOM.csv) · [B、C、D 归档](archive/BCD/README.md)

> ⚠️ 说明：这个架子就是按 Dell Inspiron M4040 做的，作者实机在用；但建模时懒得实际测量，模型尺寸是估的、不太准，只是能用。作者这台是当服务器息屏、竖着微开 V 形放置的，所以支架压键盘之类的问题都没在意。建议你先测量自家机器，再和自家 AI 一起按实测数据改模，并先打试片验证贴合，再打全套。

**[⬇ 下载作者实打工程 3MF（8 盘）](A2-mini/M4040-A2-mini-8plates-A1mini.3mf)** · [盘号对照及试装说明](A2-mini/README.md#实机试装与-3mf)

| 3MF 盘 | 对应分盘 STL | 备注 |
|---|---|---|
| 1 | 早期 00 试配 | ⚠️ 已被现行 00 取代，复打用 [现行 00 STL](A2-mini/plates/00_fit_gray/00_fit_gray.stl) |
| 2–6 | 02_left / 03_right / 04_front_L / 05_front_R / 06_power | 顺序对应 |
| 7 | 01_green | 绿件 |
| 8 | spares/M3-pilot | M3 攻牙试样 |

打印顺序：先打 00 试配、01 试胶，勿连打。材料 PETG 灰+绿，五金 M3×8×4 + M3×12×12、495 胶，详见 [材料表](A2-mini/BOM.csv)。实机照片待补（位置预留）。
正式版复现脚本保留在 `concepts/`：mini_check.py / mini_plates.py / mini_map.py / mini_views.py / stability.py；其余历史脚本与旧目录已移入 `archive/`（只移不删）。

作者实机试装时发现部分位置旷量较大，相关尺寸仍需按实物核对、优化。用胶水固定背板后，整架稳定性已满足作者的日常使用。后续可尝试裁切海绵块填缝减震，进一步减少晃动，效果待验证。

![A2 总装 STEP 正反面](A2-mini/review.png)

实机黑色转轴侧外壳横向凸出约 16 mm，厚度无明显变化。A2 已调整两边托臂和饰板，补齐底架、电源仓与绕线筒连接。先打 [00 试配盘](A2-mini/plates/00_fit_gray/00_fit_gray.stl)。[造型研究](archive/review/A-open/README.md)、[旧总装](archive/review/README.md)和[旧四分件](archive/panel-fit-A/README.md)仅供对比。

沿用 [3 号拱形底座](archive/docs/compact.md)。电源仓竖放，俯视时与红色机盖平行。[绕线细节](archive/docs/A-cable.png) · [原三档俯视图](archive/docs/parallel.png) · [底座对比](archive/docs/footprint.png) · [早期几何与静力估算](archive/concepts/compact_check.py)。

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
- 用户实机触摸发现左 Ctrl 周边发热。底壳高温区包括追加照片中黄框内整片区域。按[估算范围](archive/review/A-open/A-heat.png)留空，未实测温度。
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

> ⚠️ 本项目没有进行实际测量，尺寸来自公开规格与照片推导，不保证与你的机器完全贴合。建议先测量自家机器（底壳进风口、脚垫位置、侧边接口与电源适配器尺寸），再和自家 
