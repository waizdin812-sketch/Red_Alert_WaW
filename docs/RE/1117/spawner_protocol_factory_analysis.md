# 1117：NP2 Spawner、协议模式与 Factory 空对象故障分析

> 2026-11-17 机器码复核更正：本节优先于后文的初步推断。当前 DLL 存在直接生产入口检查 hook，且实际 NetHack 收发实现与本地源码不同。证据见同目录 spawner_init_binary_evidence.txt；前文单凭 hook 名称或本地源码做出的排除不成立。

## 深入 WinMain_SpawnerInit 的新增发现

当前 DLL 导出 WinMain_SpawnerInit 的 RVA 为 0xAB70（首选 VA 0x1000AB70）。函数检查启用字节 0x1005FB64，启用后安装下列 CALL/JMP；函数体没有 Protocol 判断。地址和目标已由当前 DLL 机器码确认，语义名称仅与本地源码对应。

| 游戏写入地址 | 实际目标 | 作用 |
| --- | --- | --- |
| 0x48CDD3、0x48CFAA | CALL DLL+0x9DB0 | 对应 StartGame |
| 0x68745E、0x68ACFF | CALL DLL+0x7CB0 | 对应 AssignHouses |
| 0x5D74A0、0x501721 | JMP 0x5D7570、0x501736 | 联盟和 AI paranoid 路径 |
| 0x7B3D75、0x7B3EEC | CALL DLL+0xB910、DLL+0xB7F0 | 真实发包、收包封装 |
| 0x52CB50、0x52C5E0 | JMP 0x52CB6E、0x52C5F8 | 片头和加载界面 |
| 0x553321、0x55D0DF | JMP 0x5533C5、0x55D0E8 | 合作模式相关 |
| 0x6843C7 | 写配置对象+0x474的四字节值 | 对应连接超时 |
| 0x658117、0x6D1639、0x699AD9 | JMP 0x658126、0x6D1640、0x69A1B2 | 外交界面、底栏及地图枚举 |

### 实际收发封装不能照搬本地 NetHack.cpp

即使 Tunnel=0，当前发布 DLL 的发送函数也对 payload 循环异或四字节 key（helper RVA 0xBA40），计算原始 payload 的 CRC，添加八字节封装后发出。接收函数要求包长大于8，验证地址或隧道标识，减去八字节头、解 XOR、比较 CRC，不符合则返回-1，最后映射来源地址。这些函数体不检查 Protocol。当前地址匹配字节非零时省略端口比较、为零时比较端口，也不同于本地源码的 RequirePortMatch 解释。

因此，本地源码只能提供参考，不能作为当前发布 DLL 逐分支的实现证明。Tunnel=0 不代表原样传输。不过对称封装正常工作时应恢复相同命令内容；当前没有事故封包证据证明它造成 RE。

### 已精确定位 MINIMCV 警告：生产合法性拦截 hook

当前 .syhks00 在游戏地址 0x4FA35D 声明长度0、混淆名 L48XN65KU0NYTS523HY8GJEDY63KH；实际导出 RVA 0xC400。零长度不是未执行的证据。它不属于 WinMain_SpawnerInit 内的动态写入表，而是 DLL 的另一项声明 hook，本次沿启动链核查发现。

结合 REGISTERS 布局与机器码：它从保存的 ECX（REGISTERS+0x20；DLL 内再放入 EDI 局部寄存器）取 House，从 EBP 取类型数组索引，从原 ESP+0x28 取对象类别。负索引会打印 Heap ID invalid、将保存 EAX 设为2，并返回引擎地址0x4FA4A0。否则调用0x48DCD0解析类型，再调用 House::CanBuild(type,false,false)，引擎目标0x4F7870。只有返回值等于1才返回0x4FA36D继续原生产路径；否则打印 House ID ... tried to produce ... illegaly，将保存 EAX 设为2并返回0x4FA4A0，绕过正常生产逻辑。状态2的业务名称尚未核实。

DLL 内字符串 VA 0x10027AE8 与1117房主 DEBUG 第46919行的警告完全对应。这证明事故前房主执行了该 hook 的 CanBuild!=1 拒绝分支。该函数没有 Protocol 判断，也不直接清零 Factory::Object。当前 EXE 原0x4FA35D只有索引符号检查，其后原路径未在这一位置执行该额外 CanBuild 拦截。

可验证假设：同一生产事件在房主返回 CanBuild!=1，另一端返回1，导致一端拒绝、另一端继续。但玩家1没有该警告不等于已经证明它返回1，还需排除日志配置、事件执行和其他分支差异；这也可能是更早状态分歧的后果。House ID为引擎索引，未核对映射不能等同房间玩家编号。没有证据说明这是建造后取消；该 hook 位于生产入口，不是取消入口。

### 必须纠正的旧判断

- 之前称没有直接生产 hook 不准确：混淆名称不能按名字筛选排除。
- 房主诊断打印对象不全可由中途崩溃解释，不能据打印条数断言 Factory 数量不同；IsDifferent 的字段语义未证实，不能当作两端对比结果。
- Factory::Object为空可为合法状态；诊断IE不证明最初RE来自对象损坏。
- 优先核对两端同一生产事件的 CanBuild 返回值及输入；目前不能认定 hook 根因，也不应直接移除合法性保护。

调查日期：2026-11-17

## 结论摘要

1117 对局在 `Protocol=2` 下仍发生 RE/IE，这**不表示启动器走了原版 YURI 网络算法**。`Protocol` 是 Spawner/游戏网络配置中的模式选择；Protocol Zero 专属改动只是在协议值为 0 时启用。值为 2 通常意味着这些 Protocol Zero 分支关闭、走非零协议路径，但 Syringe 注入的 `CnCNet-Spawner-NP2.dll` 仍然加载并运行其余 hooks 和启动补丁。

当前最合理的判断是：协议 0 的特有网络逻辑不是唯一解释；问题更可能位于两种协议都共享的启动/Spawner 功能、NP2 对官方 Spawner 的行为改动，或“通过 Syringe 注入 Spawner DLL”这一整体差异中。**现有材料尚不能将责任归到 DLL 的某个具体 hook。**用户报告的对照（YURI.exe 旧启动无问题；Syringe + NP2 新启动有问题）把嫌疑范围指向新启动链，但目前不是严格隔离变量的二进制/运行对照。

最初把 `Networking_RespondToEvent` 列为通用联机命令处理的高优先级嫌疑过于宽泛，需按源码中该 hook 的实际用途修正：它是扩展事件 `0x30` 的分派器，目前用于 Protocol Zero 的 `ResponseTime2`，并非普通建造/取消事件的通用收包器。Protocol=2 时这个 hook 仍安装，但 Protocol Zero 关闭后不应处理该扩展事件。普通游戏事件和其他共享 Spawner 功能仍需继续排查。仅从已导出的静态 hook 表看，未发现 hook 直接覆盖 Factory 诊断函数 `0x4CA430–0x4CA572` 或 SYNC 报告函数 `0x64DEA0–0x650A88`；这只能说明诊断函数没有被声明 hook 直接改写，**不能证明它们之前的生产、队列、对象析构或其他事件路径未被间接改变**。

## 对 `Protocol=2` 的解释

NP2 源码树中的 `ProtocolZero.Hook.cpp` 明确将多处 hook 命名为 `__ProtocolZero`，并在运行时检查 `ProtocolZero::Enable`。配置加载处赋值为 `ProtocolZero::Enable = (Protocol == 0)`。启用时会改变帧发送/响应时间、多人 AI 队列时序和特定事件执行；关闭时相应 hook 的代码通常返回 0，让被覆盖的引擎指令照常执行。Protocol 2 的 1117 事故说明：即使没有启用这些 Protocol Zero 专属分支，仍可出现同类现场。

需要区分“hook 被 Syringe 安装”和“hook 的修改分支生效”：Protocol=2 下 `EventClassExecute__ProtocolZero` 与 `ExecuteDoList__ProtocolZero` 入口仍可被 hook，但其 `ProtocolZero::Enable` 分支不执行，通常回到原引擎指令路径。因此不能把它们视作已启用的 Protocol Zero 模拟改动。`Networking_RespondToEvent` 本身没有该入口级条件，但它只分派扩展事件 `0x30`；其唯一当前扩展事件是 `ResponseTime2`，而处理器也会因 Protocol Zero 关闭而不更新响应时间状态。扩展事件尺寸 hooks 也只为该扩展类型提供 payload 大小。

不能据此说 Protocol 2 使用“原版 YURI.exe 网络算法”。游戏仍由 `Syringe.exe` 启动，NP2 DLL 仍通过 Syringe 的 hook 表接入；DLL 中大量通用 Spawner 功能与 ProtocolZero 无关。并且当前源代码目录是 yrpp-spawner 源码，不应未经版本/构建身份验证就当作这份发布 DLL 的逐字节源代码。

## 当前样本身份和静态结果

分析对象：仓库根目录 `CnCNet-Spawner-NP2.dll`。

- SHA-256：`a0c23ecf5d0f83d826153de7ed29d955b40b5a25a28fa52dcfa0580cc4404c9a`
- PE 内声明 164 个 Syringe hook，hook 表位于 `.syhks00`。
- 已有官方 Spawner 对照样本记录的哈希为 `156b34308700151ac0a0ce4c58741ffe5771209abe32348d23372b88fb798526`。该对照报告仅对比了相同长度的两个 DLL，记录 819 个不同字节。
- 两者的主要可解释差异是 Spawner 配置节名由 `ra2mode` 改为 `NPSE2.0`、hook 表地址重定位，以及 `LoadGame_After` 周围一处条件分支被 NOP 替代。旧对照样本的来源路径是历史 Windows 路径；其官方性/版本身份没有在此重新验证，故这个比较只能视为样本级差异，不是权威源码审计。
- NP2 hook 表中比该对照样本少 5 个声明 hook：一个 `LoadGame_After` 和四个与 Techno/Unit repair action 有关的 hooks；没有新增 hook。此项不表示所有 NP2 行为都能由 hook 表差异解释，因为 hook body 可在启动时应用额外 patch。
- 已知 hook 表与 Factory 诊断读取区、SYNC 报告写入区无直接地址重叠。静态检查不能发现未声明的动态 patch、hook 内间接调用、共享状态副作用、时序竞态或对生产逻辑的上游影响。

`Syringe.exe` 自身负责注入机制；`CnCNet-Spawner-NP2.dll` 实现 Spawner 功能。用户观察到的新旧启动路径差异还同时改变了启动器、传入参数、DLL 是否加载及其设置，不能仅凭结果把因果精确归给 DLL 某段代码。

## DLL 功能范围（从 hook 表、日志和同版本近似源码交叉归纳）

已能确认或有明确静态命名证据的功能族包括：

| 功能族 | 可见证据 | 与 Factory 空对象问题的关系 |
| --- | --- | --- |
| Spawner 初始化、配置读取、游戏启动和房屋/阵营分配 | `WinMain_SpawnerInit`、`Spawner::StartGame`、`Spawner::AssignHouses`；NP2 特有配置标识 | 中等候选。启动与玩家/房屋映射会影响生产权限、工厂归属和初始化顺序，但尚无 1117 的错配证据。 |
| 扩展事件分派与尺寸解析 | `Networking_RespondToEvent`、多个 `GetEventSize` hook；近似源码只定义 `EventTypeExt::ResponseTime2 = 0x30` | Protocol Zero 专用；Protocol=2 时不应有该扩展事件的主动发送/状态处理。不是普通建造/取消事件分发器，因此作为 1117 根因的优先级低。仍需验证当前发布 DLL 与源码构建一致。 |
| Protocol Zero 帧时序、AI 队列和特定事件执行 | `MainLoop_AfterRender__ProtocolZero`、`QueueAIMultiplayer__ProtocolZero*`、`EventClassExecute__ProtocolZero`、`ExecuteDoList__ProtocolZero` | 作为 1117 的直接必要原因，优先级下降：Protocol=2 下启用条件为假，hook 回落到引擎原路径。但通用 Spawner/NP2 功能仍在。 |
| Protocol Zero 帧时序、响应时间和多人 AI 队列 | `MainLoop_AfterRender__ProtocolZero`、`QueueAIMultiplayer__ProtocolZero*`、`ProtocolZero` 源码中的运行时开关 | 作为 1117 的直接必要原因，优先级下降：Protocol=2 下仍发生。但通用网络和事件处理仍在。 |
| 工厂/生产相关逻辑及其诊断输出 | DEBUG 的 weapons-factory 出厂日志；Factory CRC 报告由 EXE 的 `0x64FFCC → 0x4CA430` 虚调用链产生 | 生产/出厂/队列是事故现场强关联候选。没有静态 hook 直接落在已定位的 Factory 诊断读取器上，故崩溃更像诊断遍历撞上空对象，而不是该读取器本身证明了最初分歧来源。 |
| 结束/观察者/co-op、连接超时、地图枚举、界面与启动流程修补 | 源码中 `MPlayerDefeated`、`ConnTimeout`、跳过片头/载入画面、地图筛选、外交界面等补丁 | 除非能把异常配置/生命周期连到本局，否则较低候选；不少是界面或启动辅助。 |
| AI/队伍、统计与其他修正 | hook 表及 DEBUG 中的 `Create_One_Of`、创建 Team 等运行痕迹 | 与本局活动有关，但这些 DEBUG 语句不是玩家命令追踪，也不能单独归因。 |
| 异常处理与同步诊断 | `TopLevelExceptionHandler`、`TriggerTypeClass_ComputeCRC_FixCrash`、同步报告输出逻辑 | 可能改变崩溃记录和诊断行为；通常是观察/报告路径，不是生产队列 RE 的首要模拟原因。 |

注：上表的功能名称主要基于 hook 声明、随附源代码和日志字符串。当前无法证明该源码 checkout 与 DLL 精确构建对应，也没有完整反编译 164 个 hook body，因此这是功能地图，不是完整逆向规范。

## 1117 事故对因果推断的约束

1117 仅有两名玩家。`DEBUG (1).txt` 和 `DEBUG (2).txt` 是同一份记录的副本，不是第三名玩家。房主提供 `DEBUG.txt`、`except.txt`、SYNC 和 `syringe.log`；玩家 1 没有 IE，因此没有其 `except.txt` 属正常。

房主在 Frame 35966 的 Factory 诊断遍历中读取空地址并 IE，异常 EIP 为 `0x004CA458`。玩家 1 的对应 DEBUG 快照在同一同步点列出更多 Factory 队列对象，标记为不同状态；这与联机 RE 后两端 Factory/队列状态不一致相符。房主端还在 Frame 35958 记录 `House ID 1 tried to produce MINIMCV illegaly!`，并在 Frame 35956 收到一条命令。记录没有解码该命令，因此不能证明是玩家 1 建造/取消基地车造成最初 RE。Factory 报告空指针崩溃发生在已发生 RE 的诊断阶段，也不等价于“空 Factory 创建了最初 RE”。

## 按关联度排序的二进制候选

1. **生产/取消到 Factory 与 House 队列状态的共享模拟路径：中等偏高。**它与 1117 的 Factory 现场最接近，但还未锁定具体入口、单位或操作。需要在两端记录命令事件、生产队列变更和 Factory 身份，找到首次差异。
2. **Spawner 初始化、房屋归属、生产许可或生产队列相关通用补丁：中等。**1117 有 `MINIMCV` 非法生产警告和工厂出厂活动，但警告目前仅见于房主；不清楚它是 RE 前原因、RE 后果还是单端权限差异。
3. **其他 Protocol=2 仍启用的 Spawner hooks / 启动时 patch：中等。**新旧启动路径差异使其值得检查，但需要枚举各 hook body 对模拟状态的写入，并做同条件二进制/运行对照。
4. **`Networking_RespondToEvent`、event-size hooks 及 Protocol Zero 专属执行 hooks：低。**目前可读源码显示它们服务于扩展 `ResponseTime2` 或在 Protocol Zero 开启时改写引擎分支；Protocol=2 下不是普通建造/取消事件路径的直接处理器。
5. **Factory SYNC 报告自身：更像 IE 放大器/暴露者，未显示为 RE 起因。**事故中它在 Factory 对象信息查询时撞上空指针。需把 RE 首次分歧与诊断崩溃分别定位。

## 当前可下的结论

- `Protocol=2` 不是“等价于不注入 DLL / 使用原版 YURI 启动”。它只支持“Protocol Zero 专属分支并非发生该问题的必要条件”这一较窄结论。
- “只要 Syringe + NP2，不论 Protocol=0 或 2 都出现问题”若经过多次、控制变量一致的复现，会显著支持共同启动链/通用 DLL 功能关联；仍需排除 Syringe 参数、不同 DLL/EXE 配置、启动时加载模块和采集/诊断改动等混杂因素。
- 用户提供的旧方法无 Factory 空对象问题，是重要对照观察；目前仓库静态证据不足以独立确认它和新方法除启动链外完全等价。
- 不能根据现有 1117 记录认定某一 hook、某一玩家的基地车建造/取消、或 DLL 单独就是 RE 根因。

## 建议的下一步验证

1. 固定同一台机器/游戏目录副本、地图、规则、玩家/阵营、spawn 数据及 `gamemd.exe`，记录每次的 EXE/DLL/Syringe 哈希和完整命令行。
2. 做配对运行：旧 YURI 启动；Syringe + NP2、Protocol=2；Syringe + NP2、Protocol=0。确保两端使用相同组态，并重复足够次数。记录每次 RE/IE、首次不一致帧和 Factory 对象/队列身份。
3. 再做隔离：保持 Syringe 启动参数不变，仅更换已验证兼容的 Spawner DLL（或在测试构建中逐族关闭 hook）；若不能以 NP2 启动，就把这一限制记为无法比较，而不是得出 DLL 根因。
4. 对 `0x4CA458` 做完整静态调用者/对象偏移分析，并在独立测试构建中记录生产/取消事件字节、House、Factory 身份、队列变化和对象生命周期。分别定位最初 RE 与后续 SYNC 诊断 IE。
5. 对 DLL 的 164 个 hook 做地址和函数族清单，优先分析网络事件和可能写入 House/Factory/Techno 状态的 hook body；检查启动 patch 的写入范围及实际运行时内存差异。

## 调查材料

- `docs/RE/1117/DEBUG.txt`、`DEBUG (1).txt`、`DEBUG (2).txt`、`except.txt`、`syringe.log`、`SYNC0.TXT`、`SYNC1.TXT`
- `log/re_np2_diagnostic_hooks_recheck_20261114.json`：当前 DLL 的 164 个声明 hook 与 Factory/SYNC 诊断区重叠审计
- `log/spawner_variant_diff.json`：NP2 DLL 与历史官方 Spawner 样本的文件差异
- `log/re_launch_identity_static_20261114.json`：启动文件静态身份；明确注明旧 YURI 完整运行路径尚未由此文件证明
- `log/re_incidents_1108_1111_findings_20261111.md`、`log/re_sync_causality_20261111.md`：既有 Factory 故障链及 SYNC 证据边界分析
- `Ares/yrpp-spawner/src/Spawner/ProtocolZero.Hook.cpp`：近似源码树中的 Protocol Zero 条件路径
- `Ares/yrpp-spawner/src/Ext/Event/Body.cpp`、`Body.h`：近似源码树中 `Networking_RespondToEvent` 和 `ResponseTime2` 扩展事件的实现
