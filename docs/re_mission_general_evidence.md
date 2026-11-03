# 通用分析器接入命令写入证据（2026-10-31）

最新案例仍以 docs/RE/current359-20261031-analysis.md 和 triage-v2 JSON 为准；四份最新 SYNC 用于识别覆盖缺口，不从末态反推已经丢失的执行历史。历史 ZIP 保留为跨版本回归材料。

本轮新增 tools/re_mission_evidence.py，通用 load_case 现保留四类 mission call/write 记录并检查调用点、事件/线程/帧、接收对象、本地返回链接和实际目标写入。首个不同 CRC 之前的调用证据输出到 mission_evidence；跨越 CRC 截止点的未返回调用明确标为缺口，不使用截止点后的返回值解释先前分叉。

校验不要求所有命令都经过 convert→queue→target→destination 四步，允许任意已记录调用子集。未出现普通 target store 只表示未观察到该路径，不证明走了重定向分支。立即写入值和函数返回时的 final_target 分开保留；后者不同不能直接断言是静态发现的 clear 分支。对象候选 ID 尚无代际生命周期证明。

原专项验证器复用同一 target_store_chain，防止实验验收与通用分析语义漂移。通用结果新增的是本端可审计证据，尚未实现跨端命令/写入首次分叉的可靠自动归因，也未启用生产版采集。

## 验证

- 109 项针对性测试通过，包含已有 flight、event、mission、damage、controller 和 network validation 测试。新增测试覆盖任意调用子集、缺 store、错误链接/站点/线程/身份、确认值不符、CRC 截断、后续目标清空及非法身份字段。
- 复用已保存真实双进程采集 8206e2cafdac，未重复启动游戏。通用读取器两端各读取 24 次有效调用、6 对普通目标写入，load_issues 和 mission issues 均为空。结果见 re-mission-general-validation-20261031.json。
- 通用 analyze 仍将该人工实验判为 insufficient-evidence，原因是人工介入不等于实战观测证据。root_cause_confirmed=false。没有证明任何真实历史 RE 的根因或修复。

## 下一步

1. 基于已解码且一致的网络事件，设计跨端调用/写入匹配；明确模块身份、对象代际和记录覆盖要求，避免按裸地址或单一序号强行对齐。
2. 对目标重定向/清空的实际分支输入和 destination 写入补充证据。
3. 建立合法玩家飞机/机场停靠关系后做 AOE/非 AOE、致命/非致命及起降对照；保留移动和对象创建销毁的独立场景。
4. 继续 C++ 低开销采集、Python 分析及 Qt/房主收集方案；当前还不是可交付的一键根因诊断功能。

## 后续增量：跨端候选执行阶段比较

compare_missions 已接入通用分析器的 mission_comparison 和中文 HTML 报告。比较要求本地调用/写入链接有效、对局/版本/模块哈希兼容、同一已解码命令上下文及派发序号。缺端、丢记录、多派发线程、未知 planning 路径、输入不同、调用数或普通 store 覆盖不同均停止向下对齐；不靠裸指针或搜索相似 payload 重新匹配。

相同命令下分别比较调用路径、候选接收对象、实际函数、调用前 mission 状态、函数参数、写入前目标、写入来源/确认、返回状态和最终目标。相同写后值但最终目标不同，单独标为 target-return-after-confirmed-store，说明中间存在待解释变化，不能直接指定某个 clear 分支为原因。

当前仅是已采样阶段中的首次候选差异，不是完整因果链的最早错误。对象生命周期、代际、额外函数输入、全量写入与运行时补丁仍未证明，因此此字段不会单独把总体 verdict 升级成 execution-divergence-localized，更不会 root_cause_confirmed。

验证：132 项针对性测试通过，包含 JSON→通用 load/analyze→报告字段的完整流程、输入/旧值/写入来源/后续清空的区分、地址及线程号重定位不误报、丢记录/缺 store/CRC 截断拒绝归因。再次读取实际采集 8206e2cafdac，两端 24 次调用全部已采样阶段相同、比较 issues=[]，见 re-mission-comparison-validation-20261031.json。本轮没有重新启动游戏，也没有人工修改原始记录制造“实战 RE”。

下一关键工作是运行时对象生命周期与目标重定向/清空分支输入采集；上述候选比较框架不能代替这些缺失证据。
