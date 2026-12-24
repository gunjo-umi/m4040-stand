# A 短面板外观评审

已选灰底、绿色大箭头、折线上沿和右板小箭头（高 27.84 mm）。请用 [A2 机械总装和分盘](../../../A2-mini/README.md)。本页保留外观比选，机身和线材是简化参考件。

## 加大图案

两版箭头与右板上下边齐平，全高 71 mm。绿色嵌件厚 0.8 mm，正面浅槽两端开口，侧边各放宽 0.2 mm。下表为本轮总装 STEP。

![左 10 mm，右 17 mm](arrows-large/arrows.png)
![整机](arrows-large/assembly.png)
![实心圆和圆环](arrows-large/circles.png)

| 右板图案 | 左图 | 右图 |
| --- | --- | --- |
| 贯穿箭头 | [① 笔画 10 mm](arrows-large/A2-green-full.step) | [② 笔画 17 mm](arrows-large/A2-green-bold.step) |
| 圆形 | [③ 直径 38 mm](arrows-large/A2-green-disc.step) | [④ 外径 46 mm、内径 32 mm](arrows-large/A2-green-halo.step) |
| [留边对照](arrows-large/inset.png) | [原小箭头](arrows-large/A2-green-chevron.step) | [上下各留 3 mm](arrows-large/A2-green-inset.step) |

复现加大版时，后文两个 arrow 脚本都追加 `--large`，中间文件名改为 `arrow-large.json`。

## 上一轮小图案

![左实心圆，右单箭头](arrows/assembly.png)

| 右面板 | 总装 STEP |
| --- | --- |
| ① 直径 17 mm 实心圆 | [dot](arrows/A2-green-dot.step) |
| ② 约 5 mm 宽单箭头 | [chevron](arrows/A2-green-chevron.step) |
| ③ 外径 23 mm、内径 15 mm 圆环 | [ring](arrows/A2-green-ring.step) |
| ④ 留白 | [plain](arrows/A2-green-plain.step) |

![① 和 ②](arrows/marks.png)
![③ 和 ④](arrows/ring-plain.png)

右板图案按独立嵌件建模，厚 0.8 mm，槽口单边放宽 0.2 mm。打印和 495 粘接配合待试。机身下边离支承面 30 mm。按照片估算的[热区](A-heat.png)与折线上沿在正投影中相距约 9 mm。[铰链凸出](A-hinge.png)按 16 mm 估算。这两张示意图沿用先前的双条饰板。未做实机装配或温升测试。

本目录根部的 STEP 和 panel 文件夹均对应双条版。加大版存放在 arrows-large，旧版存放在 arrows。生成顺序为 concepts/open_a.py、concepts/arrow_marks.py 和 Blender 后台执行的 concepts/arrow_views.py。后两步分别传入临时目录下的 arrow-preview.json 路径和该临时目录。
