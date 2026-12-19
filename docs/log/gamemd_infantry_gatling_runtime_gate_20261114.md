# Infantry Gattling runtime gate

当前 `gamemd.exe` SHA-256：`0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`。

在 `Ares/small_Ares/gamemd.disasm.txt` 的真实函数片段中，`0x71B0F6` 通过对象虚表 `+0x84` 获取类型对象，`0x71B0FC` 读取 `type+0xCD5`（当前命名为 `IsGattling`）。非零时，`0x71B10B` 调用 `0x70E000`；零时由 `0x71B104` 跳过该调用。

这比从 `0x71B0E7` 人工进入的 probe 更强：阶段调用位于原始游戏函数内部，并由类型字段控制。现有 `gamemd_infantry_external_gatling_probe_20261111.json` 还验证了真实 Infantry vtable `0x7EB058`、类型 getter `0x51FAF0` 和 `0x70E000` 的阶段/计时行为。

## 证据边界

* 已证实：原版 EXE 存在由 `IsGattling` 控制的真实 `0x70E000` 调用点。
* 尚未证实：所有 Infantry 实例都会在自然更新或开火流程到达该片段。
* 尚未证实：规则把 Infantry 配置为 Gattling 后，真实游戏会完成阶段切换、动画、音效、存档和联机同步。
* 下一步：继续向该函数的入口/调用者追踪，确认其对象类型、更新频率和是否覆盖 Infantry；随后再设计隔离候选 EXE patch。
