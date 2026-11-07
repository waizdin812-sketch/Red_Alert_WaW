# x32dbg / WinDbg 动态记录格式

> 2026-10-27：下列旧断点角色与全字段比较方法已发现错误，不能直接用于因果分析。新计划为 docs/sync-debug-plan.json；字节证据为 docs/sync-binary-audit.json；可执行原型及更正见 docs/re_flight_recorder.md。0x64731C 是 CALL，入表点是 0x647334；0x64DE3F 调用 RNG，0x64DE70 才调用诊断捕获函数。断点发生在指令执行前，裸指针/线程号不能跨端直接相等比较。

本文地址对应 `gamemd.exe` SHA-256 `0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`。确认模块基址为 `0x00400000` 后设置断点：

```text
bp gamemd.0064C6F0   ; 真正的帧 CRC / 帧事件 CRC 比较：CMP EDX,ESI
bp gamemd.0064C6F2   ; CRC 不一致时 JNZ 到报告路径
bp gamemd.0064DAB0   ; 本地逐帧状态 CRC 计算入口
bp gamemd.0064DE3F   ; 主 CRC 完成后进入玩家/报告分类摘要，非主 CRC 分段
bp gamemd.0064731C   ; 将本地 CRC 写入 256 项环形表
bp gamemd.0064CCF2   ; TXT_OUT_OF_SYNC 通知结果点（辅助）
bp gamemd.0064DEA0   ; SYNC 报告写入函数1入口
bp gamemd.0064DEC4   ; push SYNC%01d.TXT 格式串
bp gamemd.006516F0   ; SYNC 报告写入函数2入口
bp gamemd.00651716   ; push SYNC%01d_%03d.TXT 格式串
```

`0x0064DE3F` 是主 CRC 计算完成后调用玩家/报告分类摘要的位置。`FUN_00650A90` 会按 player、House、Infantry、Building、Aircraft 重置累加器并生成 SYNC 分类值；这些是报告侧摘要，不是主帧 CRC 的直接分段。`FUN_0064DAB0` 内各对象集合的指令级边界尚待按目标 SHA-256 导出并核验，不能用猜测地址设置断点。

历史 ZIP 中的 `Frames` 是旧报告生成帧，通常不能当作该场比赛的首个失配帧。359 取证先记录 `0x0064C6F0` 首个 `event_frame`/CRC mismatch，再用历史 section 差异提示待检查对象类别；只有在同版本动态日志和可重复控制实验中连接到具体写入者，才能判断为 359 持续存在或已修复。可运行 `conda run -n waw2 python tools/build_legacy_sync_index.py "docs/RE/RE记录文档.zip" --output docs/RE/legacy_sync_index.json` 重建跨版本索引。

每次命中记录 JSONL；`frame` 必须读取游戏帧计数，不能用断点命中次数代替。当前版本 359 的直接反汇编已确认 `0x0064C6F0` 是真正比较指令 `CMP EDX,ESI`：`EDX` 来自本地逐帧 CRC 环形表 `[0x00B04474+(((event_frame-event_slot)&0xff)*4)]`，`ESI` 来自类型 `0x1C` 帧同步事件记录偏移 `+0x07` 的 CRC；前置 `0x0064C69B/0x0064C69D` 先确认事件帧等于当前帧，`0x0064C6F2` 的 `JNZ 0x0064CC61` 进入 RE 报告路径。`0x0064DAB0` 计算本地 CRC 并把结果放在 `[0x00AC51FC]`；`0x0064731C` 将其写入以帧号低 8 位索引的环形表。建议四端同时记录这几处，以及事件帧、slot、type、ID、事件 CRC、环形表 CRC、EFLAGS 和调用栈。旧候选 `0x00698A2D/0x00698C35` 仍是配置解析路径，不要使用。

报告路径断点记录格式参数、完整输出路径、调用者返回地址和打开结果。`0x0064CCF2` 是比较失败后通知路径，只用于关联报告；两类 SYNC 写函数输出大量数据，不适合每帧暂停，仅在确认进入报告路径时启用。

SYNC 内容可继续缩小观测对象：玩家报告含地图层/Logic Layer 对象、owner/type/坐标/mission；槽位报告还含 `Random Number` 与 `Offending event` 的 Type、Frame、ID、CRC、CommandCount、Delay。结合首个不同 CRC/对象 ID，向前追踪对应对象更新、命令分发或随机数消耗顺序。

```json
{"frame":55365,"address":"0x0064C6F0","event":"framesync-crc-compare","event_frame":55365,"event_slot":2,"event_type":"0x1c","event_id":1,"local_crc":"0x12345678","event_crc":"0x12345679","eflags":"...","return_address":"...","stack":"..."}
```

四个客户端各保存一份 `.jsonl`，然后执行：

```powershell
conda run -n waw2 python tools/compare_sync_debug_logs.py client0.jsonl client1.jsonl client2.jsonl client3.jsonl --output debug-diff.json
```

比较器按帧、地址和该记录在日志中的 occurrence 顺序对齐，并使用各客户端键的并集：某端没有对应记录时会输出 `missing-hit`；对齐记录会比较全部字段，因此调用栈、EFLAGS、模块基址和后续新增字段也能参与比较。输出同时列出各日志的帧范围与断点地址集合，先确认客户端启用了相同断点并覆盖相同时间段。`missing-hit` 也可能来自日志漏记或采集区间不同，不能直接等同于该客户端没有执行代码。首个不同快照只给出最早可观测边界；根因要求继续找到该状态字段的写入方，并通过只改变一个候选变量的重复联机实验验证。

注意 `0x0064DEC5` 位于 `push 0x838EB0` 的立即数内部，不是指令起点；格式串指令从 `0x0064DEC4` 开始。静态证据与其边界说明见 `docs/gamemd_sync_reverse_evidence.md` 和 `docs/gamemd-sync-ghidra-evidence.txt`。当前尚无真实多客户端断点日志，因此根因尚未证实。
