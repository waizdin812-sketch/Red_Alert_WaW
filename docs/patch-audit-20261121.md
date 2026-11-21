# 六项补丁收尾验证（2026-11-21）

正式配置由游戏引擎读取 MIX 内 INI，不依赖 extracted_mix 或测试散装 INI。正式 MIX 未修改。

## 修复

country_hunter_seeker 修复三处问题：地图缺少 Hunter 时错误清空配置；NPSE Type=24 释放路径未覆盖；退出进程后读档丢失国家缓存。现在继承缺失键、保留显式空值回退、覆盖两条释放路径，并在读档时从引擎 Rules INI 恢复。

equivalent_prerequisites 补齐 [General] PrerequisiteXXX=A1,A2,A3 配合单位 Prerequisite=XXX，任一成员满足。保留 GenericPrerequisites，同名优先；成员逗号两侧不加空格。正式 gamemd.exe 已安装修复，备份见 .temp/patch-audit/gamemd-before-*.exe。

## Windows 游戏内验证

- 反隐反潜：真实陆地步兵和真实海面舰艇验证四种组合。陆地 ADOG、DOG、E2、E1 返回 1、1、0、0；DEST、AEGIS、DLPH、SAPC 对真实 SUB 返回 1、0、1、0。关闭陆地探测需同时 Sensors=no、SensorsSight=0，这是原生探测格语义。
- 中立仇恨：排除中立平民，正常敌军仍有效；实际 MAPMGTK 在中立及敌方所属下均被排除。
- 超武：完整 PickIonCannonTarget 对显形、隐形、再次显形目标选点一致；指令验证移除隐形随机加分并保留普通评分。
- 动画所属：原生 ReleasePrisoner 实际开火，生成 YC1/YC2/YC3/YC4，所属与开火玩家一致。
- 前置条件：MIX 内两种语法实际解析，GAPOWR、NAPOWR 任一满足，GAPILE 不满足。
- 猎手：MIX 内 Russians.Hunter=HTNK，原生 Type=24 超武实际生成同属 HTNK。
- 保存、退出进程、重新载入：猎手恢复 HTNK（145），声呐字段、自定义前置编码和可建造结果保留。
- 最终成功报告均 new_ie=false，结果后额外观察至少 5 秒。

## 边界与报告

六模块最终回归：85 passed，耗时 234.75 秒。完整输出见 .temp/patch-audit/regression-final.txt。运行报告见同目录 validate_patch_audit_*-40-100.json。

尚未验证多机器联机同步、长时间密集战斗性能、地图专用 Hunter 覆盖的跨进程读档，以及弹丸命中前开火者消失的所属边界（当前保留原生回退）。中立过滤不承诺排除任意主动阵营下的所有无敌物件。

测试开发曾直接修改所属后销毁对象，破坏引擎所属登记并触发 0x4F7DEE；修正测试操作后最终真实对象矩阵未复现。该次失败不计入通过证据。

收尾恢复副本 MIX 和 spawnmap，逐字节核验备份，不保留测试游戏进程。正式 MIX SHA256：0fdd8f494c0a4f8dac697875c330240034b9012fe16190232f696f00cbe44ac2。
