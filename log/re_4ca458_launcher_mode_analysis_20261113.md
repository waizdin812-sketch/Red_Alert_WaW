# 4CA458 与两种联机启动方式：新线索分析

## 用户观察

用户报告：使用启动器的 `Syringe.exe gamemd.exe -SPAWN` 路径、加载 `CnCNet-Spawner-NP2.dll` 时，更容易看到 `4CA458` 空对象 IE；双击 `YURI.exe` 进入内置大厅时，尚未观察到该故障。当前没有按模式统计的对局总数、失步数或故障数，因此这是重要相关性线索，不是已验证的因果结论。

## 先区分“失步”与“4CA458 IE”

现有 1108/1111 证据把两件事区分开：FrameInfo（事件类型 `0x1C`）CRC 首次不一致会进入 `FUN_0064C380` 的失步处理；`004CA458` 是随后写 SYNC 报告、枚举 Factory CRC 时的空指针读取。它是诊断阶段的二次 IE，不能单独表示失步发生的原因或数量。

`FUN_0064C380` 在 CRC 不一致后读取 `0x00B04880`。Ghidra 汇编显示：

- 标志为 0 时调用 `0064DEA0` 写 SYNC 诊断；该报告遍历 Factory，并由 `004CA430` 的 `GetCRC` 读取 Factory `+58`，最终可能在 `004CA458` 的 `mov edx,[ecx]` 因空指针崩溃。
- 标志非 0 时走 `006516F0` 的另一条同步调试路径，然后显示错误；这条路径不调用 `0064DEA0`，因此不会由这次报告触发 `004CA458`。

`0x00B04880` 在 YRpp 中对应 `EnableMPSyncDebug`。所以两种模式即使有相同数量的 CRC 失步，只要该标志不同，`4CA458` 异常数量也可能不同。当前没有旧大厅和 Syringe 对局在首次失步时的该标志值；旧大厅“没有 4CA458”不能证明“没有失步”。

## Spawner 可能影响失步概率的机制

当前仓库 `CnCNet-Spawner-NP2.dll` 的 SHA256 为 `a0c23ecf5d0f83d826153de7ed29d955b40b5a25a28fa52dcfa0580cc4404c9a`，`.syhks00` 注册 164 个 hook。静态 hook 表没有直接覆盖 `004CA430..004CA572` 或 `0064DEA0..00650A89`；其中有 `Networking_RespondToEvent`（`004C6CC8`）、自定义事件长度处理，以及 Protocol Zero 的事件队列/时序 hooks。此结论只针对声明 hook 表，不排除启动 hook 安装的一次性补丁或运行时行为。

对应源码 `Ares/yrpp-spawner/src/Spawner/Spawner.cpp` 在 `Protocol=0` 时启用 Protocol Zero，将发送率设为 2，并启用响应时间事件及动态最大前进帧调整；`ProtocolZero.Hook.cpp` 在主循环、队列和事件执行路径介入。这些逻辑确实会改变网络事件调度与游戏推进节奏，是需要优先做对照的候选因素；源码没有证据显示它直接改写 Factory `GetCRC` 或 `0064DEA0`。

本地当前 `spawn.ini` 记录 `Protocol=0`、`FrameSendRate=2`，且未设置 `QuickMatch`（源码默认 false）。Spawner 源码仅在 `QuickMatch=true` 时明确将 `EnableMPSyncDebug=false`。当前配置文件不是事故当局的配置，不能据此推断玩家当时启用了哪条诊断分支。

另一个受控变量是 `-SPAWN` 自身：Spawner 会初始化多人网络参数、ProtocolVersion、LatencyFudge、RequestedFPS 等全局状态。故“新路径更容易出错”至少包含启动参数、Spawner 配置、Protocol Zero、额外事件和 DLL hook 等多个同时变化因素；不能把它们合并称为 DLL 的单一效应。

## 目前数据能与不能说明什么

1108/1111 ZIP 包只有异常文本、SYNC 文件和截图，不含事故当局 Syringe 日志、模块列表、`EnableMPSyncDebug`、Protocol/帧率参数或游戏二进制哈希。异常记录里的局部字节和当前 EXE 相符，但不足以确定当时加载了哪个 DLL、DLL 的哈希或实际安装的内存补丁。

根目录 Syringe 日志和近期运行记录能证明当前部署路径会加载上述 NP2 DLL，并能作为环境参考；它们不是 1108/1111 每一场事故的运行时模块证据。当前 DLL 的 hook 表没有直接命中故障或报告函数，只能降低“直接 hook 这两处”的可能性，不能排除 Protocol Zero 等间接影响模拟时序或游戏事件状态。

## 下一轮最小对照

每个客户端在同一局同时记录：`gamemd.exe`、Spawner DLL 和 Syringe 哈希；实际加载模块及关键 hook 目标的运行时字节；命令行；`EnableMPSyncDebug`；`Protocol`、`FrameSendRate`、`MaxAhead`、`PreCalcMaxAhead`、`LatencyFudge`、`RequestedFPS`、`QuickMatch`；首个 FrameInfo CRC 不一致帧、发送者及本地/远端 CRC；实际是否进入 `0064DEA0` 和 `004CA430`。

先在相同场景和文件下比较旧大厅与当前启动器。若两种方式都失步，只有新方式进入 `0064DEA0`，优先查 `EnableMPSyncDebug` 分支差异；若新方式首次失步显著更多，再保持入口一致，仅切换 Protocol 0/非 Protocol 0，并逐端保持同一配置，观察事件序列首次分歧点。只有再单独对照 `-SPAWN`、Spawner DLL 和配置项，才能归因到具体因素。不能让同一对局的不同客户端混用协议或 EXE。

## 2026-11-13：Protocol Zero 优先隔离变量

用户补充的观察是：使用启动器经 `Syringe.exe gamemd.exe -SPAWN` 的方式更常遇到 `4CA458`，直接双击 `YURI.exe` 进内置大厅暂未遇到。它提高了 Spawner 启动路径的嫌疑优先级，但仍是未控制场景数的相关性；“未遇到 4CA458”也不排除发生过没有走进该崩溃诊断分支的失步。

本轮核对仓库配置与 Spawner 源码后，新增一个可直接隔离的变量：仓库根目录 `spawn.ini` 当前设为 `Protocol=0`、`FrameSendRate=2`。`Spawner::InitNetwork()` 在 `Protocol=0` 时启用 `ProtocolZero`，强制 `FrameSendRate=2`，并初始化动态 `MaxAhead`/延迟级别；无论 Protocol 值如何，它还会设 `ProtocolVersion=2`、`LatencyFudge=0`、`RequestedFPS=60`。Protocol Zero 的声明 hooks 会改变多人事件队列发送、事件执行/跳过、MaxAhead 与响应时间调度。因此这是比“DLL 直接改坏 Factory 对象”更具体、也更容易做对照的假设路径：它可能改变事件时序/输入到达帧，令原有确定性分歧更容易显现，但当前没有证据证明它造成任何一次首次 CRC 失配。

根目录 `spawn.ini` 同时含单人对 AI 的设置，不能视作群友事故配置。源码也不等于当前 `CnCNet-Spawner-NP2.dll` 与源码逐字节同版本；164 个声明 hook 的静态表审计仍不能覆盖 hook 执行时的内存补丁及所有间接状态效应。

建议按以下顺序做配对测试，并确保同一对局所有客户端协议/版本一致：

1. 先固定入口为 Syringe/Spawner、固定 EXE/MIX/地图/规则/玩家操作，只比较 `Protocol=0` 与 `Protocol=2`。两侧均记录首个 FrameInfo CRC 分歧帧和 `EnableMPSyncDebug`，不能只数 `4CA458`。若仅 Protocol Zero 改变首次分歧率/位置，再追其事件队列和生产取消命令；若首次失步无差异但 4CA458 数量变化，应检查诊断分支/标志差异。
2. 再固定实际生效的 Protocol 与网络参数，比较当前 Spawner DLL hooks 启用和不启用；记录 DLL/Syringe 哈希、加载模块、启动参数和关键地址运行时字节。此项需使用隔离测试环境，不能让混合协议客户端进入同局。
3. 最后才比较 `YURI.exe` 内置大厅与 Syringe 入口。入口、网络初始化和 Spawner 本身同时变化，只有前两项已建立基线后，结果才有解释力。

每次至少收集：完整对局所有客户端的 `gamemd.exe`、Spawner DLL 与规则/地图哈希；Syringe 实际加载模块及参数；生效的 `spawn.ini` 网络项；首次 FrameInfo CRC 失配的帧、事件类型、发起方、双方 CRC；该帧是否进入 `0064DEA0`、`EnableMPSyncDebug` 值及是否抵达 `004CA430`。旧大厅如没有 4CA458 也要有失步首帧记录，才能区分“无失步”和“无二次 IE”。

## 证据与限制

- `docs/RE/1108/analysis/factory_ghidra.txt`：`FUN_0064C380` 的 CRC 分支、`B04880` 两路径及 `0064DEA0` 调用。
- `docs/RE/1108/analysis/补充_旧大厅与Syringe及先失步后IE.md`：异常栈和报告调用链证据。
- `tools/audit_re_spawner_diagnostic_hooks.py` 与 `log/re_spawner_hook_table_20261113.json`：对当前 DLL 哈希锁定后的 164 条 hook 表检查；故障和报告代码范围的直接 hook 重叠均为空。
- `docs/RE/1108/analysis/launch_path_result.json`：历史异常栈及当前 EXE/DLL 身份摘要。
- `Ares/yrpp-spawner/src/Spawner/Spawner.cpp`、`Spawner/ProtocolZero.cpp`、`Spawner/ProtocolZero.Hook.cpp`：公开源码机制；尚未证明源码提交与当前 DLL 完全同源。
- 上述结论是静态二进制/源码与历史日志分析，没有进行真实双端复现；VM `WAW-Test-Windows` 当前为关机状态。

## 新的 Factory 清理扩展交叉核对（2026-11-13）

当前仓库 `gamemd.exe` SHA-256 为 `0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`。只读解析其 PE 节表得到：Factory 清理函数 `0x4C9FF0` 跳转目标 `0xC2EFB4` 位于映像基址 `0x400000` 下的 RVA `0x82EFB4`，落在 `.lyd` 节（RVA `0x827000` 起、虚拟大小 `0x23000`）内。AutoLoad payload 所在 `.aloini` 节则从 RVA `0x84B000` 开始。当前二进制确实含 `.aloini`，但 `0xC2EFB4` 不在该节内；这排除了“该跳转就是 `.aloini` payload 内代码”的说法，不能据此排除该清理扩展与其它补丁/构建内容有关，也不能证明其来源或运行时行为未被 DLL 影响。

这条检查没有证明 AutoLoad 无关：当前 EXE 是带定制节的组合构建，而玩家事故时使用的 EXE 哈希尚未取得；同时这段 `.lyd` 代码调用的 House 计数更新、产品对象虚调用以及后续 Factory 清空/销毁，仍可能与其它机制交互。下一步需拿到事故机器的 EXE 哈希和节表，并在同一份 EXE 上对比有无 Spawner 时 `0x4C9FF0`、`0xC2EFB4`、`0x64DEA0` 的运行时字节及首次 CRC 分歧记录。

随后又将 `0xC2EFB4` 起始的 0x300 字节与仓库内 4 份 EXE 逐字节核对，窗口 SHA-256 均为 `ba5284b674cbe720e09206413ca19216cb8d873bcec15b6c7d5b987fbd8f9d0c`：当前 `gamemd.exe`、357 跳转版（`gamemd_357_jump_bfrt_非常完美.exe`）、357 AutoLoad 版（`gamemd_357_jump_iniautoload.exe`）和 359 Randomset 版（`gamemd_359_combined_randomset.exe`）。尤其是 357 跳转版已包含同一段代码，而该文件构建早于 INI AutoLoad payload；所以 `0xC2EFB4` 这段 Factory 清理扩展不是由当前 AutoLoad payload 新增的。整个 `.lyd` 节哈希在 357 与 359 文件之间不同，结论只覆盖这 0x300 字节，不能外推整节相同。上述文件均为仓库构建产物，不足以证明事故玩家使用了其中任何一个版本。

当前最能解释“有 4CA458 与没看到 4CA458”的具体可检验链条仍是：Spawner/Protocol Zero 改变事件调度或启动状态，影响首次确定性分歧；随后诊断配置决定是否调用 `0064DEA0` 枚举 Factory，空 `Factory.Object` 使 `004CA458` 二次崩溃。要支持这条链，必须分别观察首次 FrameInfo CRC 分歧与是否进入 Factory 报告。没有 `4CA458` 不能单独作为没有 RE/失步的证据。
