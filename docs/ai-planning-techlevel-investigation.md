# AIPlanningCount / TechLevel=-1 调查（尚未完成修复）

目标：在保持玩家不能建造 TechLevel=-1 建筑的前提下，AI 能按
AIPlanningCount 规划和建造此类建筑，且不发生 IE。

## 已观察证据

2026-11-21 当前 NPSE 2.0 #359 镜像的 AIPlanningCount 解析在
0xC2E223..0xC2E237，结果存入 BuildingType+0x17C6（单字节）。
规划生成函数入口 0x5054AE，0x5056C1 跳转到 0xC2C331。
该扩展通过重复扫描建筑将同一类型加入候选集合，0/1 均保留一次，
正计数重复指定次数。TechLevel 位于 BuildingType+0x634。
0x505584..0x505592 使用有符号比较，-1 不因科技等级被排除。

当前实际 MIX 规则里已有 EAGMINAI、NACASH、NASAM23、GAPILL09、
GAPILL10、GAPOWRFRAAI 等同时使用 TechLevel=-1 和正 AIPlanningCount。
这不能证明所有场景安全，也不能说明用户报告有误。

隔离游戏进程内用 GAPILLUP02，归一化前置/阵营/SW 限制，设置
TechLevel=-1、AIPlanningCount=3，调用实际规划生成函数，得到三个
对应 BaseNode。将三个节点置于计划前端后调用 AI_BaseConstructionUpdate
0x4FE3E0，House+0x564C 被设置为该建筑索引 809，未新增 IE。
这只证明规划和选择目标，不证明建成数量、完成放置或原故障已修复。

更长的观察尝试未在 110 秒内达到指定帧数，测试失败（无新增 IE），
不能计为行为通过。

## 诊断工具

在已准备的隔离副本中运行：

```text
conda run --no-capture-output -n waw2 python tools/validate_ai_planning.py
```

脚本读取 `.temp/ai-planning/staged.json` 中 clone 路径；该路径须为
此前建立的 waw-animation-damage-test-* 副本，不修改正式资源或 EXE。
JS 对 TechLevel=1/-1、AIPlanningCount=0/1/2/3/16/127 做规划计数诊断。
报告 `.temp/ai-planning/validate_ai_planning-40-100.json` 的
diagnostic_only=true 不等同于修复验收。

## 尚需定位

需要用户故障的 except.txt、建筑段名及配置，或能够复现的场景。
必须继续核对实际生产、放置、重复建造/重建路径，保留玩家不可建造语义。
目前未注册猜测性补丁、未改默认列表、未改变正式 gamemd.exe 或 MIX。
该任务仍未完成。

## 后续生产诊断（2026-11-21）

新增 `tools/validate_ai_planning_production.js`，由同一 Python runner 的
`--fixture validate_ai_planning_production.js` 运行。对有建造厂的真实 AI
设置 Production / AutoBaseBuilding 并发出建造目标，观察 300 帧无 IE，
但未建成目标，因此不能用作建造成功证据。

进一步确认虚表 +0x94 是 FindFactory (0x5F7900)，返回的是 Building 指针，
并非生产结果。House.GetPrimaryFactory(6,false,5) 返回空，说明该场景
尚未建立对应防御生产 Factory。隔离进程内经原生分配器及 0x4C98B0
构造 Factory，再调用 DemandProduction(0x4C9C70)，返回 1 且 Object
非空。该目标仍为 TechLevel=-1、AIPlanningCount=3。随后 60 帧无 IE。
这证明产品创建路径可以运行，不证明正常 AI 工厂注册、生产完成、放置、
重复建造均正确，也不证明原报告已修复。

测试途中一次错误的 Frida ABI 字符串 cdecl 被拒绝，改成 mscdecl 后运行
成功；该工具调用错误不是游戏 IE。最终报告仍 diagnostic_only=true。
截至本轮仍缺少用户故障日志或确定性复现场景，不发布推测性引擎改动。

## 阻塞复核

连续三轮调查后重新核对：docs/IE 仍仅有磁暴坦克日志，没有本问题的
except.txt；没有仍在运行的游戏/测试进程。现有报告证明规划计数及手动
工厂产品创建可运行，但不包含用户所报崩溃，不能据此选择修复指令。
生产报告最后的“300 frames”是旧描述，实际该次 started=90、progress=150，
只观察了 60 帧；之前另一次独立诊断才观察到 390 帧。不得混为同次结果。

当前阻塞：缺少可识别故障路径的证据。解除阻塞所需任选一项：
对应 except.txt 的实际路径；可复现的建筑段名、完整有效配置和触发步骤；
或可复现的存档/地图位置及运行条件。收到后继续定位并实现 patch，
保留玩家不可建造和 AI 按数量规划/建造的原目标。尚未实现新补丁。
