# 随机状态与 SAV 读档分析

## 结论

游戏中有两套不同用途的 `Randomizer`：

- `0x00886B88` 的全局对象，主要供战局外/RMG 等逻辑使用；
- `ScenarioClass::Instance + 0x218` 的 Scenario 对象，供战局内的 AI、箱子、生还者、触发器和生产等随机逻辑使用。

`Randomizer` 的布局来自 `Randomizer::Random()`（`0x65C780`）和构造函数（`0x65C6D0`）：

```text
offset  size  meaning
0x000   1     Disabled
0x001   3     alignment/padding
0x004   4     Next1
0x008   4     Next2
0x00C   0x3E8 250-entry state table
total   0x3F4
```

构造函数接收一个 seed，先生成 250 项表；`Random()` 每次取表中两个位置异或，再递增并回绕 `Next1`/`Next2`。构造函数内部从 0 开始递增的值只是表生成循环索引，不是第二个可配置 seed。因此没有 `DeterministicRNGWorkSeed` 这一概念。

## InitRandom 的实际路径

`InitRandom` 从 `0x52FC20` 开始。普通和 `-SPAWN` 的分支都在函数前部，随后分别在 `0x52FDD4` 或 `0x52FE5C` 创建 Scenario 和全局 Randomizer。确定性 Hook 放在 `0x52FC28`，即所有分支之前，同时写入：

- `Game::Seed`：`0x00A8ED94`；
- seed override：`0x00A8ED98`。

当 `DeterministicRNG=No` 或配置不存在时，Hook 不写任何状态；这与原版行为相同。DLL 用 `gamemd.exe` 所在目录的绝对 `spawn.ini` 路径读取配置。原因是 Win32 Profile API 对裸文件名的搜索规则并不保证使用进程当前目录；实测裸名读不到仓库根目录的 `Yes`，绝对路径可以读到。

## SAV 保存了什么

反汇编显示：

- `ScenarioClass::Save`：`0x689310`，向 `IStream` 写入 `0x3740` 字节的完整 Scenario 对象镜像；
- `ScenarioClass::Load`：`0x689470`，从 `IStream` 读回同样的 `0x3740` 字节。

因此存档不是“保存 seed，读档时重新生成随机表”。它直接恢复 Scenario 对象，其中包含 `Randomizer` 的 `Disabled`、`Next1`、`Next2` 和全部 250 项状态表；同时也恢复单位、AI 任务、路径、生产队列、触发器、计时器、当前帧等状态。读档后 AI 行为完全相同，正是因为随机流位置和整个战场状态都被恢复，而不是只因为 seed 相同。

SAV 是 OLE Compound File，实际战局数据在 `CONTENTS` stream；其他 stream 保存场景名、版本、玩家等元数据。游戏本体确实包含 Westwood LCW 分块过滤器和控制码 `0x80`（结束）、`0xFE`（填充）、`0xFF`（回溯复制），但不能据此把 `CONTENTS` 的开头直接当作一个独立 LCW 块：实测这样做时，首个终止符的返回长度与头部字段不吻合，说明存档管线在它之前还有尚未还原的封装或过滤状态。仓库里用于 SHP 的 `decode80` 是另一种跳零格式，也不能用于 SAV。因此本文不声称已经从 OLE 原始字节完整解出 Scenario 镜像；“完整保存 `0x3740` 对象、读回同样长度”来自保存/读档代码路径本身的直接证据。

## 两次新局实测

在同一份 `spawn.ini`（`DeterministicRNG=Yes`、seed `1454240813`）下，连续无人操作启动两局，DLL 在固定帧读取两套 Randomizer 的语义状态哈希：

```text
frame   Scenario   Global
0       86E4A191   5E0ED065
60      A012F65D   DAFD6DAF
300     768A21F2   CAC6519F
900     965EF4C5   E0FFC583
```

第二局四行逐项完全相同。这证明在前 900 帧内两套随机流的状态、消费数量和消费顺序一致；读取只发生在已有战场帧 Hook 中，没有拦截或改写 `Randomizer` 方法，因此不会引入此前诊断 Hook 的跳板崩溃风险。
