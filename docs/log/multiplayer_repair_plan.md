# 联机故障排查计划（2026-10-17）

## 验收目标

使用 waw2 启动 WAWlauncher.py，经现有 n2n 分区和多人房间启动，验证双方加载、无 AI 对局、有 AI 对局、不同颜色/队伍/出生点及多次重新开局。虚拟机通过只能证明该组合，不替代此前失败的远程玩家组合。

## 工作顺序和证据

1. [进行中] 固定官方与 WAW 样本、EXE/DLL 哈希和当前源码；逐项对照本地 Settings/OtherN 与共享 House 配置。已有报告是线索，需重新验证二进制。
2. [已完成（静态/仿真）] rea-clean 因本机无 Ghidra provider 未能执行深度分析；PE/Capstone/Unicorn 工具已分析 NP2 初始化、玩家排序、UDP bind/send/recv 和 CRC 路径，并保存地址与仿真结果。
3. [已完成（静态）] 三个 EXE 补丁在独立副本重放后逐字节匹配当前 EXE；运行时改写与快照后 CRC 风险已用原始函数仿真验证，仍需真实失败局采样。
4. [已完成（代码/回归）] 生成器已统一真人按颜色、AI 按房间顺序的共享编号，修正观察者映射并记录全部 OtherN 端点；waw2 回归测试通过。
   另外，直连 n2n 模式现在拒绝缺少玩家虚拟 IP 的配置，避免静默把 `[OtherN].Ip` 写成房主 IP。
5. [进行中] 核查统计 Hook 安装时机。联机意图必须在加载前明确，不能用加载期尚未初始化的 is_lan 状态放行写入；覆盖层和所有写入口都须核查。不将禁用统计称为完整功能修复。
6. [待完成] 本机/虚拟机动态对照：默认/禁用运行时统计，原始/补丁 EXE，官方/NP2 DLL（仅独立测试目录）。记录进程、模块、CRC、异常、帧数和真实 UDP。
7. [待完成] 对此前远程失败组合收集同局双方 UDP/运行时证据，分别确认未到包、拒包、崩溃和不同步；依据证据修复后重复有/无 AI 验收。

启动器现在在每个客户端启动前记录 `[MP][RUNTIME_FILES]`（gamemd、NP2、spawn.ini、spawnmap.ini 的 SHA256），并在启动后记录 `[MP][PROCESS_RUNTIME]`（实际 PID 和可见模块）。这两类日志是远程失败复盘的首要证据。

## 当前事实与限制

- `UDP_ROUTE` 检查只能在 n2n 已连接、当前虚拟 IP 有效时解释。断开 n2n 后，Windows 为历史 `10.128.x.x` 地址选择物理网卡是正常的路由结果，不能单独证明此前联机失败的原因。
- 房主和客户端现在都会在启动前执行该检查；客户端检查失败会通过 `game_prepare_failed` 通知房主，避免房主等待超时。

- 官方两人两 AI 样本 PlayerCount=2；当前生成器已保持真人数量，并把 AI 数量单独写入 `AIPlayers`。
- 当前生成器已按引擎顺序统一真人颜色排序、AI 房间顺序、联盟和出生点编号。
- NP2 报告记载 248 个代码 CRC 块；先前对话的 48 是误读。CRC 是各进程自身快照，不要求双方注入地址一致。
- 先前统计补丁修改尚未完成验证，不能宣称已修复。
- rea-clean 已构建；原生深度分析仍因本机未配置 Ghidra/IDA/Hopper 而不可用。已用独立的 PE/Capstone/Unicorn 只读工具取得本地 NP2 证据。
- 文件相同作为用户提供的前提；运行时密钥/读取内容用于定位实际收发，不将磁盘不一致当作默认解释。

## 已取得的二进制证据

- [multiplayer_binary_evidence.json](multiplayer_binary_evidence.json) 记录 NP2 的 `BE10` 主校验器、`BA20` 失败跳转、`C010` 快照和 `C110` 密钥初始化；三个 EXE 补丁从 `.temp/release/gamemd.exe` 隔离重放后，逐字节得到当前 `gamemd.exe`。
- [multiplayer_crc_emulation.json](multiplayer_crc_emulation.json) 在原始 x86 函数仿真中验证：代码快照建立后改写 `702E44`、`70300F`、`70337D`、`7015D2`、`4F9628`、`502866` 或 `5C9A2A` 对应块会进入 `BA20`；改写发生在快照前则不会。这证明运行时统计 Hook 是真实兼容性风险，但不证明每次远程卡住都由它触发。
- 官方 `syringe.log` 显示官方启动的是 `gamemd-spawn.exe`，识别到 `Ares.dll`、`CnCNet-Spawner.dll`；日志中没有成功加载 Phobos（目录中的文件为 `.ddll`）。当前启动器日志显示启动 `gamemd.exe` 并加载 `CnCNet-Spawner-NP2.dll`。两者不是同一运行时组合，不能仅以文件哈希相同推断行为相同。
- 官方开源 Spawner 的初始化代码确认：`Tunnel.Port=0` 时游戏绑定 `[Settings] Port`；每个 `[OtherN].Port` 会参与来源端口匹配。当前启动器固定使用 1234，双方样本因此端口一致且能在虚拟机中工作；官方样本的 `Port` 是隧道分配的端口标识，不能直接当作随机本地 UDP 端口建议。
- 已新增收包仿真 [multiplayer_receive_emulation.json](multiplayer_receive_emulation.json)：原始 NP2 收包函数在错误 GameID/密钥/短包时返回 -1，来源 IP/端口不匹配时正常交付但不会归到对应玩家；加载条不动与“静默拒包/来源不匹配”兼容。
- 已新增 [../../tools/collect_np2_runtime.py](../../tools/collect_np2_runtime.py)（只读内存采样）。未来失败局在游戏仍存活时运行它，可直接确认实际 GameID、密钥、隧道端点、来源匹配开关和 8 个对端表项，不再依赖推测。
- 官方 `CnCNet-Spawner.dll` 与当前 `CnCNet-Spawner-NP2.dll` 长度相同但 SHA256 不同；对齐比较得到 819 个变更字节，其中只有一个 `.text` 变更（RVA `0x5d98`：官方条件跳转改为 NP2 的两个 NOP），其余为 `.syhks00` 代码钩子表和字符串/元数据。该结果没有发现 NP2 收发函数本体被改写；不能据此把 NP2 判定为网络收包 bug。
- 进一步按 Syringe 的 16 字节 `hookdecl` 解析（包括零长度声明），官方 DLL 有 169 个声明、NP2 有 164 个；NP2 去掉的 5 个有效钩子是 `LoadGame_After`、两个 `TechnoClass_WhatAction__AllowAlliesRepair` 和两个 `UnitClass_WhatAction__AllowRepairFlyMZone`。源码显示 `LoadGame_After` 只处理初始观察者败北后的观察者状态，另外四个是维修行为；它们不是网络收发或 AI 初始化钩子，因此没有证据把它们解释为“带 AI 一秒后卡死”的原因。

## 运行时诊断记录

启动器现在在安装目录以历史兼容的 `cmd` 命令行形式启动 `Syringe.exe`，并为每局生成 `doc/mp_runtime_<GameID>_<时间>.jsonl`。实测本构建的 Syringe 直接 `shell=False` 启动会静默跳过日志和调试流程，已恢复 `shell=True` 以保持原始注入语义。记录包含 Syringe PID、gamemd 实际 exe/cwd/命令行、加载的 Syringe/CnCNet 模块、UDP 1234 端点、退出状态，以及 `gamemd.exe`、NP2 DLL、spawn.ini、spawnmap.ini 的逐次 SHA256。该文件会在加载卡住时继续每两秒追加，因此不依赖 UI 是否还能响应。

每条 gamemd 快照还会尽力读取 NP2 的 `raw_game_id`、旋转 GameID、key、session、frame、tunnel port 和 8 个 peer 槽位。读取权限或模块枚举失败会写入 `np2.available=false`，不会阻止启动。

这份日志可以确定本机是否真的运行了预期文件、NP2 是否注入、是否创建 UDP 1234 socket、进程何时退出；它不能单独证明远端网卡收到了某个 UDP 包。要把“包未到达”和“包到达后被 NP2 拒绝”区分开，仍需两端同时保存该 JSONL，并在失败窗口抓取 UDP 1234（Windows `pktmon` 或 Wireshark）。没有第二个活跃端时，任何声称已经从原理上证明远程失败原因的结论都不可靠。

官方启动日志还带有 `-LOG`；当前启动器现已追加该参数，以便保留 gamemd 自身的错误/同步日志。官方的 Ares/Phobos 注入参数没有直接复制到 NP2 链，因为当前目录没有同一套 Ares/Phobos 运行时，盲目加入会制造另一种运行时组合。
