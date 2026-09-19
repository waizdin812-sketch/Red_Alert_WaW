# 南十字星第一版交付记录

生成命令：

```text
conda run -n waw2 python tools/southern_cross/research.py
conda run -n waw2 python tools/southern_cross/build_map.py
conda run -n waw2 python tools/southern_cross/validate_map.py
```

文件：

- `maps/southern_cross_coop.map`：两名玩家，澳洲/美国联盟。
- `maps/southern_cross_single.map`：单人测试镜像，盟军可控单位归并到第一玩家。
- `tools/southern_cross/PLAN.md`：分阶段制作计划与逻辑约束。
- `tools/southern_cross/research/novel.txt`：完整 DOCX 段落提取。
- `tools/southern_cross/research/rulesmd.ini`：实际规则提取。
- `.temp/renderer/out/southern_cross_coop.png`：合作版渲染图。
- `.temp/renderer/out_single/southern_cross_single.png`：单人版渲染图。

当前五个阶段按时间链串联：第三防线、幸存者与求救信号、高地与天气塔、交叉雷区、尤里基地。触发器、事件、动作和标签均有对应条目，渲染器能读取两张地图。

实机仍需验证任务文本 CSF 标签、触发动作在当前 NPSE/Ares 版本中的语义、敌方持续生产和胜负条件。现有地形压缩包来自可运行的测试地图容器，后续地形迭代应在保持 IsoMapPack5 合法的前提下替换为麦夸里岛原创布局。
