# 当前 EXE359 新记录与通用因果追踪进展（2026-10-31）

## 目标与来源

用户提供 docs/RE/new/SYNC0.TXT 至 SYNC3.TXT，说明来自当前启动器及当前 EXE、昨天发生的 RE；按本次对话日期，用户所述发生日为 2026-10-30，未由报告独立验证。文件里的 2001 年 Release Build 是构建标签，不是事故日期。

本批用于完善跨案例因果诊断，不把一份 SYNC 的差异等同于根因，不把机场/AOE 假设套到所有事故。旧 ZIP 继续保留为跨版本搜索线索；当前批单独归档，不把旧事故默认算作 359 已复现或已修复。

四份报告自报 NPSE #359，报告帧均为 23374。当前本地 gamemd.exe SHA256 为 0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba；没有本局每端二进制/配置清单，不能据此断言四端实际加载文件完全相同。原文件保持不变，哈希、大小、原始行号见 current359-20261031-triage-v2.json。

## 已观察事实与时间边界

- 四端均有 256 个 CRC 槽，其中 248 槽一致，槽 71–78 共 8 槽不同。每个不同槽均分为 SYNC0/1 与 SYNC2/3 两组，不能用多数或房主作真值。
- 在“每槽保存不晚于报告帧的最近一次帧值”的假设下，这 8 槽对应 23367–23374，候选首差帧为 23367。此为保留窗口内 CRC 首差，不能当作第一个错误写入；快照写入时序仍须动态证据确认。
- 四端 offending event 均为 type 28、frame 23374、delay 6。按当前 EXE 已审计的比较语义，实际比较来源帧为 23368、槽 72。0/1 本地 494e5710、收到 ID2 的 2af1e46d；2/3 本地 2af1e46d、收到 ID0 的 494e5710。事件发送方不是责任方。
- 当前帧有 12 类摘要不同，涉及飞机、动画、建筑/类型、弹体、工厂、House、步兵/类型、粒子/系统、载具。分类摘要不是主 CRC 的直接可加分量，也不提供因果先后。
- 末态对象行出现 JUMPJET/LUNR 朝向、速度/坐标差异，FV 炮塔朝向差异，以及 Balkan 建筑列表中 NAMISLAA 行数差异。这些都是观察边界；对象列表序号并不是跨端稳定身份，缺行也不能直接证明哪端创建/删除出错。
- 两组 Printed Random Number 不同。报告路径本身可能消耗随机状态，此字段不是初始 seed，不能据此归因 seed。

## 可复用成果与更正

tools/triage_re_sync_case.py 提供一个 incident 的只读批处理，保留所有星号分类标题（包括旧解析器漏掉的 Bullet Type's）、owner/type 状态块、MAP/LOGIC 层、CRC 环、offending event；输出每块摘要与最多六个序号差异例子。内部保留字节可逆映射，显示编码异常不作为内存损坏依据。输出拒绝覆盖现有文件。

命令：

    conda run -n waw2 python -m tools.triage_re_sync_case docs/RE/new --exe gamemd.exe --legacy-index docs/RE/legacy_sync_index.json --output <新的JSON路径>

首版 current359-20261031-triage.json 的 Special (9) Aircraft 块误吸收了 MAP/LOGIC 层，已由 v2 修正；首版保留作过程记录，不再用作状态块结论。v2 是本次有效输出，Special (9) Aircraft 实际无差异。历史索引为 31 事件、93 文本、30 同帧同版本可比较事件；旧索引漏 Bullet Type's，相关缺失不能解读为零发生。

## 转成通用采集要求

1. 每端开局前采集并绑定 match_id、client_id、模块/配置身份；可按任意分组比较，支持 2 对 2、单端落后和缺端，不以房主作为正确答案。
2. 同时记录 frame CRC 写入、同步事件创建/执行及 event_frame-delay，回退到首次分叉之前的共同检查点。固定 256 帧仅是现有快照窗口；未来环形飞行记录的容量和保留时长需经负载实测决定。
3. 持续记录对象出生/销毁与代际身份、owner/目标/关联变更，记录字段旧值、新值、调用点、命令/父调用序号；处理地址复用、对象表插入和枚举顺序差异。
4. 保留通用 RNG 调用/状态写入、命令派发，再按证据扩充伤害/AOE 候选枚举与筛选、机场停机/关联释放、飞行/移动状态及工厂创建链。当前样本只说明这些覆盖不能缺，不能证明其中某条就是本次根因。
5. 分析器从“首次 CRC 分叉”回溯“首次有语义的对象/分支分叉”，再查该值的上游写入和输入。遇到未覆盖写入、缺端或丢序号，明确输出缺哪段证据，不能拿末态差异填补因果。
6. 用多类触发/未触发对照验证：机场有无飞机、AOE/非AOE、致命/非致命、停机/起降、对象创建销毁与移动。修复或受控反事实消除分叉后，才提升到根因已证实。

## 本轮采集器可靠性修复

修复 record_re_flight.py 在 finally 中 return 导致异常被吞、retained 模式 status 停留 recording、启动失败也跳过 detach 的问题。新增 RetainedHookOwner 强持有 session/script，实验宿主只在已拥有的进程退出后释放；进程仍活着时拒绝释放。该模式只允许隔离实验，不是生产退出方案。

双端 harness 不再让 retained 模式覆盖显式 teardown_observe；combat 采用专项验收，保留一般分析器对人工介入实验的 insufficient-evidence 判定。专项验收增加完整序号/行数、重复帧、内部 CRC 缺口、match/client 身份及清理证据校验。validated 只有带 run report 的完整实验通过才为 true；trace_validated 仍独立。

新实验 docs/re-network-combat-owned-lifecycle-20261031.json，experiment-c2c94b9a168a：六条原生网络攻击在双端执行，机场被摧毁；共同帧 0–850 共 851 帧连续一致，两端 stopped，0 dropped/probe_errors，无 injector 原生异常，已拥有进程全部清理，输入全部恢复，专项 experiment_validated=true。这是同机双进程、无飞机、人工攻击的基线，未复现真实历史 RE，也未覆盖不同物理机器。一般分析器仍正确标记人工介入不是观测性实战证据。

随后加入一个 Neutral ORCA 的“飞机存在”变量，未把它标记为已停机或已建立关联：docs/re-network-combat-aircraft-presence-20261031.json，experiment-e39630d9021c。两端共同帧 0–770 共 771 帧连续一致，进程清理、输入恢复和原生异常检查均通过，专项 experiment_validated=true。这只证明对象加载和同一网络攻击链在“有飞机但未完成停机语义”条件下可稳定运行；不能推出机场飞机 RE，也不能代替下一步真实原生停机/返航命令。

运行目录内旧 SYNC 文件只作为末态磁盘制品列出，未证明属于本轮，不能据其存在宣称本轮发生 RE。旧 clean 实验 a42c39e3435f 的 recording 状态不回填、不追认成功。

此前退出阶段实验表明异常在 probe.stop 卸载阶段后出现；字节还原一致、已跟踪活动上下文为零仍不足以证明具体机制，也不能完全排除潜在模拟错误。此次保留 hook 至 owned process 终止的成功仅证明受控实验的退出路径可用。

验证：waw2 中 test_re_sync_triage、test_re_flight_controller、test_re_network_validation、test_re_probe_reuse、test_re_combat_scenario 合计 27 测试通过，并完成上述真实双进程基线。

## 继续工作

通用根因功能仍未完成。下一步在已稳定的双端基线上加入通过原生网络事件建立的飞机关联及 AOE/非AOE 对照，补对象生命周期/首次字段写入；同时保留移动和创建销毁的独立验证场景。随后实测采集成本、落实 x86 C++ 采集核心、Python 离线分析和 Qt/房主收集接入。当前没有任何真实历史 RE 的已证实根因，不能宣称一键分析已可交付。
