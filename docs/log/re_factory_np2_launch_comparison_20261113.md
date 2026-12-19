# 4CA458 与 NP2 启动路径对照线索（2026-11-13）

## 当前结论

玩家新增报告：通过启动器以 `Syringe.exe gamemd.exe -SPAWN` 启动、注入 `CnCNet-Spawner-NP2.dll` 时，更容易触发 4CA458；双击 `YURI.exe` 进入原版大厅时，玩家尚未观察到该故障。这是有价值的调查线索，但目前没有各方式的对局次数、暴露时长、RE/IE 总数及对应二进制身份，不能据此估计风险比或认定 DLL 因果。

尤其要注意，`0x4CA458` 在已分析样本中是生成 SYNC 报告时读取空 `Factory+0x58` 的二次崩溃；真正需要解释的仍是它之前的首个 FrameInfo CRC 分歧。NP2 与故障的关系至少有三种可能：直接写坏 Factory 状态（目前没有直接写点证据）、通过事件/时序路径间接影响模拟状态，或只是与另一组启动差异相关。

这不是“只差 DLL”的已知对照。当前仓库中的两个程序身份不同：

| 文件 | 大小 | SHA-256 |
|---|---:|---|
| `gamemd.exe` | 5,570,560 bytes | `0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba` |
| `YURI.exe` | 319,488 bytes | `7c7359d070f0cc6000fef936dff80873ab742211e3b3910f744597370fc03c81` |
| `CnCNet-Spawner-NP2.dll` | 394,240 bytes | `a0c23ecf5d0f83d826153de7ed29d955b40b5a25a28fa52dcfa0580cc4404c9a` |

因此两种体验还可能同时改变了游戏主 EXE、初始化流程、`SPAWN.INI` 参数、网络协议与大厅实现。`YURI.exe` 是否再启动其他进程以及实际运行模块，尚未从玩家那次运行的进程记录中确认。

## 与 4CA458 的静态交叉检查

- 现有崩溃样本中前 7 份异常在 `0x4CA458` 以 `ECX=0` 执行 `mov edx,[ecx]`，属于 Factory CRC 诊断输出中的空指针读取。它可能是模拟已失步后生成诊断信息时发生的二次崩溃，不能直接视为最初 RE 的根因。
- 对 SHA-256 为 `a0c23e...4c9a` 的 NP2 DLL，其 `.syhks00` 区段声明了 164 个 hook。按目标地址范围比对，声明 hook 没有直接覆盖 Factory CRC 函数 `0x4CA430–0x4CA572`，也没有直接覆盖 SYNC 报告写入区 `0x64DEA0–0x650A89`。
- DLL hook 清单确实包含事件队列、事件执行、事件大小、响应时间和网络回调入口，例如 `0x647BEB`、`0x647EB4`、`0x647DF2`、`0x4C8011`、`0x64C598`、`0x64B660` 及 `0x4C6CC8`。这说明 DLL 会介入网络/事件调度，但仅凭这些入口不能推断其造成 Factory 空指针。
- `ProtocolZero.Hook.cpp` 的实现进一步表明这些不是纯网络传输 hook：启用时它会改变 AI multiplayer 事件入队时机、帧号/发送率参数、MaxAhead、部分事件执行路径，并跳过 `Empty`、`ProcessTime`、`ResponseTime2` 等 do-list 项。若当前 NP2 二进制与仓库源码一致，这些改动有能力影响事件调度和玩家模拟状态到达顺序；但代码本身仍不证明首个 CRC 分歧由此产生。
- 当前启动器源码明确将目标设为 `gamemd.exe`，命令行为 `Syringe.exe "gamemd.exe" -SPAWN -LOG`；多人 `spawn.ini` 生成器写入 `Protocol=0` 和 `FrameSendRate=2`。Spawner 源码据此启用 Protocol Zero，设置帧发送率、预计算 MaxAhead，并由 hooks 调整队列和响应时间处理。因此用户描述的两种路径至少在 EXE、Spawner 和网络调度配置上存在多项变化。
- 清单审计只覆盖 `.syhks00` 声明入口。它不包含 hook 函数运行后动态应用的一次性代码补丁，也不能排除对模拟状态的间接影响。
- 仓库内 `yrpp-spawner` 源码显示，启用 Spawner 后会额外执行启动期补丁，包括替换 `StartGame` 调用、House 分配调用及 UDP `SendTo`/`RecvFrom` 调用。它们可能影响开局初始化或事件到达时机，需与实际 DLL 版本逐项核对；目前没有证明它们更改了 Factory `+0x58`。

## 可成立与不可成立的解释

目前最值得优先检验的解释是：Protocol Zero / Spawner 的事件调度或启动期补丁改变了事件批次、时序、开局状态建立顺序，从而提高潜在模拟状态差异的概率；状态已经失步后，Factory CRC 报告再读取合法为空的对象并在 `0x4CA458` 二次崩溃。这个解释与“hook 没直接覆盖 Factory CRC 函数”并不矛盾。

最新只读 Ghidra 追踪把 Factory 候选进一步收窄：`0x4CA5A0` 对队列项调用 vtable `+0x40` 后按有符号结果判负；对照当前 YRpp vtable 声明，此槽为 `GetArrayIndex`。负值意味着队列类型对象没有有效数组索引，而不是某种正常产品类别被 Protocol Zero 调度错过。若该状态真实出现，队列项弹出后 `0x4FAA10` 会无条件返回，Factory 可继续留在 SYNC 注册表且 `+0x58` 为空。这个机制要求无效/未注册类型状态，尚无事故现场证据；NP2 只能作为改变发生时序的待测因素。

当前证据不支持断言“NP2 DLL 写坏 Factory.Object”，也不支持断言“原版大厅修复了根因”。Factory `+0x58` 的合法清空路径已被静态确认，单次空值可能是生命周期中的正常状态；未知的是报告遍历时是否不应包含该 Factory，以及最初 RE 前双方模拟何时开始分叉。

## 下一步对照实验

1. 先固定环境并盘点每个现有样本：双方各自的 `gamemd.exe`、DLL、Syringe、`SPAWN.INI`、规则/地图及启动参数哈希；记录每种方式的对局数、总分钟数、首个 RE/IE/CRC 分歧帧。没有暴露量分母时，“更容易”只保留为玩家观察。
2. 做可控的三组两端成对测试：A 为同一 `gamemd.exe` + Syringe/NP2 + `Protocol=0`；B 尽可能保持同一 EXE/启动与配置，但停用 NP2，并确认实际走到的大厅、协议和 spawn 参数；C 在同一安装副本中走 `YURI.exe` 原版大厅。先验证 B 是否真能启动并建立可比联机；若 B 无法保持相同初始化语义，就不能把它称为 DLL-only 对照。
3. 若 B 可比，再以两端同时切换的方式分离 Spawner 启动补丁与 `Protocol=0` 调度（`Protocol=1`/原版协议）。之后再单独对照 `YURI.exe`。每次只改变一个因素，并随机交错测试顺序以减少版本/时段偏差。
4. 每局采集模块清单与加载顺序、主 EXE 内存补丁摘要、实际协议配置、首个双方帧 CRC 分叉和对应事件、Factory 注册表/生命周期 ID、`+0x58` 写入前后状态及异常阶段。优先级是找到首个状态分叉；只统计是否出现 4CA458 会混淆原始 RE 与诊断阶段二次 IE。最终玩家侧采集器仍需满足 EXE-only、不依赖 DLL 的发布约束。

判读方式：若同一 EXE 下 A 相对 B 更常在相同场景/操作序列中先出现 CRC 分歧，才支持 NP2/其调度路径提高风险；若只在 C 未观察到而 A 有，仍可能是 `YURI.exe`/大厅/初始化/规则等任一差异。若 A、B 首次 CRC 分歧率相近而只有 A 更常在 `0x4CA458` 崩溃，则应继续查异常处理与诊断报告生成路径，不应把它解释为 NP2 导致了原始失步。

## 证据来源与限制

- `log/re_spawner_hook_table_20261113.json`：NP2 DLL SHA-256、164 条声明 hook 及 Factory/SYNC 直接覆盖检查。
- `log/re_factory_object_write_review_20261113.json`：Factory `+0x58` 已确认生命周期写点及 `0x4CA430` 诊断 vtable 方法。
- `log/ghidra_factory_queue_probe_20261113.txt`：对当前 EXE `0x4CA5A0`、`0x4FAA10`、`0x4FB0E0`、`0x4CA1A0` 和 `0x4C9FF0` 的只读指令及伪代码；与 `Ares/small_Ares/yrpp4ida.h` 的 vtable 布局一起确认队列项使用 `GetArrayIndex`。
- `log/re_incidents_1108_1111_findings_20261111.md`：既有异常定位、SYNC 边界及二次崩溃判断。
- `Ares/yrpp-spawner/src/Spawner/Spawner.Hook.cpp`、`Spawner.cpp`、`ProtocolZero.Hook.cpp`：仓库源码中 Spawner 启动期补丁及协议事件调度路径。源码与当前 NP2 DLL 构建身份尚未完全校验，故这里只作待核验解释。
- `launcher_lib/ui/multiplayer_window.py` 与 `launcher_lib/core/mp_spawn_config.py`：确认启动器的目标命令和生成的 `Protocol=0` 配置；这证明仓库当前 launcher 的设置，不证明所有旧对局或玩家本地文件内容完全相同。
- 本轮 REA MCP 指定 Ghidra provider 时报告未配置（`GHIDRA_INSTALL_DIR` 为空）；没有声称完成新的 REA 函数级动态分析。此前已保存的 Ghidra 审计结果只用于已列出的 Factory 事实。

## 本轮补充：Protocol 对照的准确边界

再次核对 `Spawner.cpp:436–461`：`Protocol != 0` 只会关闭这里的 ProtocolZero 分支，并从配置读取 FrameSendRate；之后仍然无条件设置 `Game::Network::ProtocolVersion = 2`，且仍经过 Spawner 的 UDP 初始化。因此 **NP2 + Protocol=1 不能叫做“原版大厅协议”**，只能作为“保留 Spawner、关闭 ProtocolZero”的受控对照。也不能直接移走 DLL 再传 `-SPAWN`，把无法进入同一初始化流程的结果作为 DLL 因果证据。所有参与端必须使用一致配置。

源码进一步确认：`ProtocolZero.Hook.cpp` 的 `0x647BEB/0x647EB4/0x647DF2` 介入 QueueAIMultiplayer；`0x4C8011` 改变 EventClassExecute 的分支；`0x64C598` 跳过 Empty/ProcessTime/ResponseTime2 的指定 do-list 处理。这些说明存在应测量的事件调度差异，不证明调度实现错误。确定性联机中，单纯网络变慢或延迟改变本不应产生模拟分歧，必须查明是否存在事件缺失、重复、执行帧/顺序不同，或同一事件输入下状态已不同。当前未完成源码与 DLL 的逐函数对应，不把源码事实提升为全部二进制行为事实。

### 下次现场必须区分的两类结果

1. 首次失步：双方同一模拟帧 CRC 首次不一致，以及该帧之前事件的来源玩家、事件类型、目标帧、入队/执行顺序和原始有效载荷。按每端本地序号记录，不以墙钟时间对齐，不比较对象指针作为跨端身份。
2. 二次崩溃：进入 SYNC 的帧、Factory 注册表条目、对象生命周期序号、House/生产类别、当前产品身份、队列项类型索引、最后一次生产请求及 FindFactory 结果。合法空产品也应记录，不能把全部空对象当成内存损坏。

EXE-only 记录器的设计约束：游戏过程中先写固定大小内存环形缓冲区，避免每次事件同步写盘改变时序；失步入口先保存缓冲区，再进入原诊断流程。记录覆盖区间、环回次数及丢弃计数，不能把已覆盖的历史声称为完整复盘。DLL/模块和启动配置身份可在开局记录一次。内存补丁指纹需在 Syringe 完成注入之后取得，仅磁盘 EXE 哈希不足以比较运行代码。对诊断空指针的保护只能作为保全报告的独立候选，不能宣称修复首次 RE；尚未完成实现与双端验证，不向玩家发布。

本轮没有更改生产 EXE、NP2 DLL 或启动器默认协议，没有启动或宣称完成双端复现。
