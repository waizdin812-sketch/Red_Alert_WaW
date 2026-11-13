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

## 证据与限制

- `docs/RE/1108/analysis/factory_ghidra.txt`：`FUN_0064C380` 的 CRC 分支、`B04880` 两路径及 `0064DEA0` 调用。
- `docs/RE/1108/analysis/补充_旧大厅与Syringe及先失步后IE.md`：异常栈和报告调用链证据。
- `docs/RE/1108/analysis/launch_path_result.json`：当前 EXE 与 NP2 DLL 身份及声明 hook 表摘要。
- `Ares/yrpp-spawner/src/Spawner/Spawner.cpp`、`Spawner/ProtocolZero.cpp`、`Spawner/ProtocolZero.Hook.cpp`：公开源码机制；尚未证明源码提交与当前 DLL 完全同源。
- 上述结论是静态二进制/源码与历史日志分析，没有进行真实双端复现；VM `WAW-Test-Windows` 当前为关机状态。
