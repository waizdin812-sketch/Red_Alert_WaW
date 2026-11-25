# Fuck_RE 验证日志

## 当前部署 · 缓冲区无损压缩与跨玩家比对

游戏目录中的 DLL 已升级到 schema 3，SHA-256 为 `dd0116134e858c2cbc67e1fe988dcd1c16747215f91f8e1b799033ab32f1da75`。上一版 DLL 已按哈希备份。每个逻辑帧采集后就生成共享的 LZ4 压缩基准或相对基准的无损 XOR 差分。RE 与 Ctrl+L 将已编码的历史块直接写入原来的 `DEBUG.txt`，同时采集并压缩触发时刻的状态。游戏线程不再展开逐对象文本。下列数字来自 Wine 10 上的实际对局。

| 验收项 | 结果 |
|---|---|
| 联机每人单次导出 | 第 96 帧双方各保存此前 64 帧和触发快照。A 端 3,067,655 字节，B 端 3,067,737 字节，均约 2.93 MiB。此前同场景的旧报告约 201 MiB。 |
| 历史缓冲 | 旧联机样本的 64 帧历史有效载荷为 20,650,117 字节，新版 A 端为 3,055,460 字节（2.91 MiB）。进程还使用原始采集工作区和当前基准的工作副本。 |
| 游戏内导出耗时 | 同地图、种子、速度和计时模块的单人遭遇战，在第 96 帧计时原生报告调用至返回。旧版 9,037.586 ms，新版 68.901 ms，当次 DEBUG 报告约 6.24 MiB。完整的原生 SYNC 写入也在计时内。 |
| 普通采样与手动导出 | 此次遭遇战普通帧采集与压缩总耗时中位数 13.51 ms，P95 为 15.45 ms。80 个游戏帧间隔中位数 32.00 ms、P95 33.19 ms，最大 97.09 ms。实际窗口按 Ctrl+L 在第 1213 帧导出此前 64 帧，约 15.04 MiB。 |
| 字节级还原 | 将一份真实旧联机导出的同一批帧送入新版缓冲及写入器，再离线生成完整文本。Linux 阅读器还原的 211,197,021 字节经逐字节比较完全一致，随附 Windows 阅读器在 Wine 中得到相同全文哈希，SHA-256 均为 `5c77b4685f4595d7a2414ba78c7f0d7a09d2c0401d361aa8101808457f09593f`。 |
| 双端原生对照 | 两端各自的第 96 帧均对齐原生 43 类、11,447 条对象累计 CRC、354 条层记录、4 个玩家和 59 条单位与建筑明细。两端第 32–95 帧逐帧对照原生历史文件均通过 64/64。第 97 帧取历史槽 80，两端均对齐 436 行和 256 个 CRC 槽。 |
| 差异定位 | 在另一场双客户端对局中，由测试模块仅在 B 端第 95 帧将 E2 步兵（UID 1068463）的生命值由 125 改为 124。比对工具从两个压缩 DEBUG 中定位到第 95 帧、Infantry CRCs 第 0 项、该单位及两个生命值；前 63 个完整帧的同步字段对齐。另一场未加入该改动的对局覆盖 64 个公共帧和同帧触发快照。 |
| 回归 | 便携式环形缓冲测试、19 项 Python 测试和两个 Win32/Wine 夹具通过。包括压缩块损坏与截断、3 份玩家记录逐对比较、本地地址归一化、失效引用、两个 RE 入口、采样期间零 DEBUG 写入。 |

复核文件在 [compact-5901](../../.temp/fuck-re-build/compact-5901/)。[A 端实测 DEBUG](../../.temp/fuck-re-build/compact-5901/diff-a/DEBUG.txt)、[B 端实测 DEBUG](../../.temp/fuck-re-build/compact-5901/diff-b/DEBUG.txt)、[两端差异报告](../../.temp/fuck-re-build/compact-5901/controlled-comparison.txt)来自受控差异对局。游戏根目录的 DLL 只采集状态。测试修改仅在隔离目录的验收模块中执行。玩家向分析者提供各自完整的 `DEBUG.txt` 即可，展开与比较命令见[使用说明](README.md)。

### 原生 RE 弹窗与游戏退出

在同一场 Wine 双客户端对局中，测试模块从第 96 帧开始改变 B 端本地同步 CRC 环。游戏在第 256 帧处理收到的帧信息时自行检测到校验不一致，走原生 RE 报告、弹窗和退出流程。两端均使用上方已部署 DLL。测试模块仅在弹窗路径开始处观察日志。

游戏准备显示 `TXT_OUT_OF_SYNC` 时，独立的只读文件句柄已读到 `HISTORY_END trigger=256`。弹窗确认前记录的完整导出段有 3,053,795 字节。向窗口按回车后，日志记录了 `Failure executing DoList` 和游戏主循环结束，Syringe 正常退出。确认游戏进程消失后重新打开 DEBUG，该导出段的 SHA-256 仍为 `eb702bd21856bac3fabe3cf85168922a460582352462942213e449b4bf8a0236`。离线还原得到第 192–255 帧及第 256 帧触发快照，64 帧连续完整，缺失 CRC 和渲染错误均为 0。触发快照与该次原生 SYNC 的 43 类、11,447 条对象 CRC、354 条层记录、4 个玩家和 59 条单位及建筑明细相符。[弹窗路径观察值](../../.temp/fuck-re-build/compact-5901/re-popup/at-recon-dialog.txt) · [游戏退出后保存的 DEBUG.txt](../../.temp/fuck-re-build/compact-5901/re-popup/DEBUG.txt)

## 上一版部署 · schema 2 · 2026-11-25

以下为升级前的 32 位 DLL 验证记录。SHA-256 为 `93fcc91fa9a4982a067118263e844a900c847be96d066c0acad8fbaa0a4fb7cf`，对应仓库内 NPSE #5901。旧 DLL 按完整哈希保存在 `.temp/fuck-re-build/Fuck_RE.before-c106dae75e94a7446d3d55d1741cd6fda6058d131cbcc7944ec717aa46b3db5c.dll`。

| 验收项 | 实测结果 |
|---|---|
| 每帧信息广度 | 两个实际游戏进程在同一场本机 UDP 联机中各自对照原生报告。第 96 帧的 43 栏、11,447 条对象累计 CRC、354 条层记录、4 个玩家、59 条单位及建筑明细、256 槽 CRC 环、随机数和触发事件全部相符。 |
| 连续历史 | 对两端第 32–95 帧的普通采样逐帧解码，并与游戏为这 64 个历史槽逐一生成的 MPDEBUG 文件对照。两端均通过 64/64，涵盖玩家、单位、地图层和逻辑层的历史明细。 |
| 导出路径 | 在游戏内分别调用两个原生报告入口进行可重复验收。第 97 帧指定原生槽 80，两端各对齐 436 行历史明细与 256 个 CRC 槽。第 1205 帧向游戏窗口发送 Ctrl+L，导出第 1141–1204 帧，连续完整 64 帧，缺失校验和渲染错误均为 0。 |
| 可读性 | 逐帧单位明细保留，另有按动作区间合并的 `behavior` 和反向目标关系 `locked_by`。机器解码可按帧写入 JSON。 |
| 回归 | 16 项 Python 测试、8 个可移植 C++ 程序和 2 个 Win32/Wine 夹具通过。Win32 夹具包括正常采集期间零 DEBUG 写入、两个 RE 入口、历史槽选择、失效指针、按帧去重和卸载。 |
| 帧间隔 | 同一张遭遇战地图、种子 2345、速度 2，每次测 80 个帧间隔。关闭记录器时中位数 32.076 ms、P95 33.168 ms；启用已部署 DLL 时中位数 38.234 ms、P95 84.256 ms。此次开启后的长帧明显，流畅度仍有改进空间。两份原始计时保存在下方证据目录。 |

Linux 上用 Wine 10 运行 Syringe 和 gamemd.exe。两个客户端各用一个 Wine 前缀和一个 Xvfb 虚拟屏幕，通过 GDI 渲染并在本机 UDP 联机。两端都加载了用户补充的 Blowfish.dll。隔离测试目录使用 binkw32.dll 占位库跳过过场视频。测试模块在约定帧调用原生报告入口，数值取自运行中的游戏。这次没有观察到自然发生的 RE。

双端可复核证据在 [acceptance-5901](../../.temp/fuck-re-build/acceptance-5901/)。每端保存 `DEBUG.txt.gz`、完整 SYNC、64 份历史槽报告和计时结果。以下命令从仓库根目录执行。

```sh
d=.temp/fuck-re-build/acceptance-5901/client-a
python tools/fuck_re/compare_sync.py "$d/DEBUG.txt.gz" "$d/SYNC0.TXT"
python tools/fuck_re/compare_sync.py "$d/DEBUG.txt.gz" --history-slots "$d"
```

### 客户端 A 的 DEBUG.txt 大小

[完整实测日志](../../.temp/fuck-re-build/acceptance-5901/client-a/DEBUG.txt) 共 633,843,867 字节（604.5 MiB）。三次导出各自追加 64 个历史帧与 1 份触发快照，触发帧分别为 96、97 和 1205。文件共有 195 份状态记录，按帧号去重后为 131 个逻辑帧（32–97、1141–1205）。每次导出约 201 MiB。逐行统计，外部数组文本占 32.86%，对象累计 CRC 占 29.34%，十六进制归档数据占 24.88%。180 行 `behavior` 合计只有 39,359 字节。[7 行原文摘录](../../.temp/fuck-re-build/acceptance-5901/client-a/DEBUG-preview.txt) 来自第 1205 帧手动导出。

### 无损压缩与 RE 导出计时

在 Linux / Wine 10 上另起一场同地图遭遇战，加载上方 SHA-256 对应的已部署 DLL。在第 96 帧由测试模块调用游戏的原生 SYNC 报告入口，使用 QueryPerformanceCounter 对调用至返回计时。此次同步调用耗时 **9.038 秒**，包含游戏写原生 SYNC、记录器生成详细文本并将其写入 DEBUG。记录器当次追加 217,827,479 字节（207.7 MiB）。这是一次受控触发的实际游戏测量。

另取客户端 A 的第一段联机导出（211,197,021 字节，201.4 MiB），预先将全文读进内存。在本机同一临时文件系统上做三次纯顺序写，提交给操作系统耗时 0.201–0.206 秒，包括强制刷盘在内共耗时 0.789–1.301 秒。这项独立测量不包含 CRC 重算、文本生成和游戏的原生报告。

用 Zstandard 1.5.5、单线程、32 MiB 窗口无损压缩已经生成的文本。单次导出为 3,088,493 字节（2.95 MiB），压缩耗时 0.51 秒。包含三次导出的完整 DEBUG 从 633,843,867 字节变为 [6,625,288 字节（6.32 MiB）](../../.temp/fuck-re-build/acceptance-5901/client-a/DEBUG.txt.zst)。两份样本均已解压并与各自原文核对 SHA-256。完整文件解压后的 SHA-256 是 `630cb8d73bbac65441a8ff54fa4535490b18ad6e7ba5d0acf1e8c86be924162b`。

```sh
zstd --single-thread --long=25 -3 DEBUG.txt -o DEBUG.txt.zst
zstd -d DEBUG.txt.zst -o DEBUG-restored.txt
```

如果要缩短游戏线程的停顿，可以在触发时先保存环形缓冲里的完整基准帧、后续差分、独立触发快照以及所有报告元数据，随后离线用现有渲染逻辑展开 CRC、数组和单位行为。此方案的验收条件是从同一份采样重建完整旧格式报告并逐字节相符。本次实测仅涉及当前 DLL 和文本的离线无损压缩。

## 分阶段检查记录

仓库内固定 EXE 的版本函数返回 `NPatch Special Edition 2.0 #5901`。历史样本
`docs/RE/1124/1/SYNC0.TXT` 的版本行是 #359。该文件用于核对栏目和可读格式，
同帧数值对照使用当前 EXE。

- 已从采集到导出接通 Object、Mission、Radio、Techno、Foot 和四个具体 Techno 类。归档 Radio 槽、两组目标引用、与第一组平行的威胁值、目标身份、原始浮点字节、逻辑帧和会话。对比机器码的 720 组累积输入覆盖四个基类与四个具体类。测试比较 Value、待提交字节数和待提交缓冲字三项。
- Foot 使用游戏平方根查找表。记录实际使用的表项和 x87 控制字。原生浮点转整数会改变后续计算的控制字，重建过程以整数运算还原。
- 已增加四种单位类型的共享和派生校验、House 和基地节点队列、队伍、触发器、工厂、弹体、动画、粒子等校验。三组 Python 差分测试分别覆盖具体类、类型字段序列及其他报告例程。工厂调试输出只在测试用的模拟器中屏蔽。
- 已补玩家名、颜色、目标与导航 XY、建筑地基中心、地图与逻辑层顺序及累计校验、会话与网络记录。导出还生成按连续动作合并的 `behavior` 行，逐帧快照保留。
- 常规采样移至 0x55DE81 写入下一逻辑帧号前。Ctrl+L 独立检测，RE 保留原生报告。目前增加了单独标记的触发瞬间快照，便于与同时生成的 SYNC 对齐。
- 压测夹具通过 30 帧保留下限，Wine 中的早期候选 DLL 通过 40 帧引用身份与运动数据归档测试。本轮 15 个 Python 测试已通过，随后新增的实机采样点、扩展字段和导出路径仍需整体测试。
- 已在 Linux 的独立 Wine 10 前缀中用 Xvfb 启动 Syringe 与 gamemd.exe，产物在临时游戏目录。用户提供的 Blowfish.dll 已通过实际加密初始化。由于缺少 Binkw32.dll，此次无过场动画测试使用临时视频不可用夹具。正在处理显示模式并验证真实逻辑帧、热点耗时和同帧 SYNC。

### 15:10 实测进展（北京时间）

Wine 的游戏测试在 `/tmp/re-waw-match` 运行，使用专用 Xvfb 屏幕 `:117`、独立 Wine 10 前缀、GDI 渲染和仓库的 Syringe。启动命令由临时批处理传入 `Syringe.exe "gamemd.exe" -SPAWN -LOG`。开发用合作地图在场景加载期间退出，本轮改用启动器从 `expandmd96.mix` 读取的 `4countrymusic.map`。原生 SYNC 对照模块仅供临时目录使用。

本轮候选构建已通过 15 项 Python 测试和 8 个可移植 C++ 程序。增加了每帧采集及压缩用时、原生层成员类别与所属国家、精确到触发入口的额外快照。真实对局结果另记。

### 15:12 首次真实对局同帧对照

`4countrymusic` 单人对 AI 已进入游戏。测试模块在逻辑帧 96 请求原生 SYNC，记录器接收了实际报告入口。第 32–95 帧连续 64 帧，末尾 64 帧完整，缺失累计 CRC 和读取错误均为 0。与实际生成的 `SYNC0.TXT` 对照，43 栏中 11,451 条累计 CRC、358 条地图和逻辑层记录的坐标、256 槽全局 CRC 和随机数均相同。单帧约 20.5 MB、12,483 个不同对象，导出约 380 MB。初版在 Wine 上报告平均 10 FPS，正在检查每帧成本。另两项 Wine 夹具已通过 100 帧双 RE 入口及 40 帧运动、目标引用、无常规磁盘写入验证。

### 15:29 四类单位及帧间隔

隔离地图加入步兵和飞机后，在当前 EXE 的同一个原生 SYNC 中核对了玩家、四类单位的任务与坐标、目标、导航、朝向、载具运动字段和地图层成员的类型、类型索引、归属。与原生写出的 11,445 条对象 CRC、346 条层记录、4 个玩家、60 条单位和建筑明细均一致。中文名按游戏原始低字节对照，DEBUG 保留完整 UTF-8 姓名。

对同地图、同种子、同游戏速度做了单进程 A/B 测试。第 16–95 帧内，关闭记录器的帧间隔中位数 32.076 ms、P95 33.168 ms，运行候选的中位数 32.058 ms、P95 37.563 ms。候选的 64 帧连续且完整，手动快捷键也已在真实游戏窗口触发。现已启动两个独立 Wine 客户端通过回环 UDP 联机，并另行检查可选 MPDEBUG 历史槽。

### 15:33 双客户端实测

两个独立的 Wine 客户端通过本机 UDP 组成同一场对局。第 96 帧，两端各自与原生 SYNC 的 11,447 条累计 CRC、354 条层记录、4 个玩家和 59 条单位明细逐项相同。两端均保留前 64 个完整逻辑帧。256 个同步 CRC 槽中已有 96 个非零值。

此局的两个原生报告自身在 Infantry Type 的第 19 项 `BOND` 出现首个累计 CRC 差异。两份归档能还原该类型指向的 1,512 字节步兵序列表，偏移 21、25、29、33 等处确实不同。当帧两端的同步 CRC 环和 RNG 仍一致，此样本使用测试触发，不能把该表的差异认定为自然 RE 的成因。

## 先前分阶段审计（以下状态以当时构建为准）

### Fuck_RE acceptance audit — 2026-11-25

Goal remains open. A successful synthetic smoke test does not prove parity with SYNC.

Pinned EXE SHA256: 6106557fab93c9be51e8d160a76d09be0befaa2c929e23ef94f81232b062fdc5.
Independent reference: docs/RE/1124/1/SYNC0.TXT.

## Native report evidence

| Content | Native evidence | Current implementation / remaining work |
|---|---|---|
| Object category CRC sections | 0x64F2D3–0x650Axx | 43 categories, including Bullet Type's at 0x650464. All membership arrays captured; native per-object CalculateChecksum results still missing. |
| Native object checksum | 0x64F302 calls vtable+0x34 with Checksummer | Must audit pure calculation or reproduce it; raw memory hash is not equivalent. |
| CRC history | 0x64E1DB–0x64E1FC reads 256 words at 0xB04474 | Candidate archives all 256 words in every frame and prints CRC[i] lines. |
| Player details | 0x64E21B–0x64E2A8 | House bytes captured, but player display/country UI strings and color pointed-to records not fully captured/rendered. |
| Infantry / Unit / Building / Aircraft details | 0x64E307–0x64EC70 | Raw instance plus mission/position/health/target readable. NativeFacing.h and Python decoder now reproduce current body/turret facing from archived timers, verified against actual 0x4C93D0 for 1003 inputs. Navigation target coordinates and vehicle locomotor track/index/speed still need parity verification. |
| Vehicle locomotor properties | 0x64E717–0x64E7D1 reads object+0x674, invokes slots 0xBC/0xC0/0xC4 | NativeLocomotor.h now reads audited Drive/Ship fields at interface+0x54/+0x58/+0x48 and default -1 getters. Verifies runtime getter machine bytes before reading; unknown/patched methods explicitly unavailable and increment issues. All actual in-game locomotor coverage still requires verification. |
| Map and Logic layers | 0x64ECAC–0x64F1DB | Ordered membership captured; native coordinate contribution/aggregate CRC not yet reproduced. |
| Random Number | 0x64F1EE calls 0x65C780 on Scenario+0x218 | NativeRng.h and decoder now preview from archived bytes; direct-readable RandomNumber output. Python differential test executes actual EXE 0x65C780 in Unicorn for 103 states including wrap, same-index and disabled cases. C++ test verifies matching result and no input mutation. |
| Offending event | 0x64F250–0x64F2A9 / 0x651FDC–0x652046 | Candidate now copies packed 14 bytes at trigger time from NoMPDEBUG ECX / MPDEBUG EDX. SyncEvent.h prints Type+0, signed ID+2, Frame+3, CRC+7, CommandCount+0xB, Delay+0xD; decoder retains metadata. Invalid pointers produce unreadable, manual exports not_applicable. |
| Version/CPU/FPS/latency/network metadata | 0x64DF52–0x64E1BC | FPS numerator/divisor, max-ahead, latency, game speed and frame-send rate now captured/readable. Version/CPU and network peer records remain. |

The report mutates 0xAC51FC and advances RNG. Invoking it every frame is not acceptable.

## Retention

Candidate ring now retains at least 30 sampled frames after warmup under byte-budget
pressure; 64 MiB is a soft target. It rebases dependent frames before eviction and
never clears history solely because an individual frame exceeds that target.
Portable pressure regression runs 100 changing frames, verifies a 30-frame floor,
consecutive frame numbers and exact decoding. This does not prove live sampling
has no gaps or issues, nor does it resolve memory exhaustion / per-frame data caps.
Dump reports actual consecutive and complete_consecutive depth explicitly.
Overall minimum-30 complete live frames acceptance remains open.

## Readability and legacy behavior

ReadableHistory.h renders archived frames only at dump time; no live-memory access.
HIND regression verifies type resolution, mission names, position and target changes,
and reverse locked_by observations. Missing observations are labeled
no_longer_observed (not assumed destroyed); first observations are not assumed spawn.
Legacy snapshot/relation exports remain no-ops; equivalent observation is derived
from full frames, but readable owner UI names, exact facing and 10-second compressed
behavior history are not yet restored. Player command causality was never established
by the old snapshots and must not be claimed.

New category appended at group ID 54 to preserve old schema-2 group meanings.
Readable records are interleaved with machine records; decoder ignores readable lines.

## Next implementation gates

1. Extend frame format with report globals, external references and trigger metadata.
2. Audit native checksum routines and add per-frame equivalent values without changing simulation state.
3. Guarantee >=30 retained frames after warmup; stress capacity and loss signaling.
4. Finish readable native fields and all-unit behavior summaries; test address reuse and unresolved objects.
5. Compare recorder/native output on the same live frame and validate state/RNG invariance and frame cost.
6. Build and deploy only the verified final DLL; leave goal active until these gates pass.

## Work continuation

Candidate output is .temp/fuck-re-build/Fuck_RE.dll; root DLL has NOT been
updated in this goal turn. Build uses /tmp/waw-fuckre-toolchain/
llvm-mingw-20240619-msvcrt-ubuntu-20.04-x86_64/bin/i686-w64-mingw32-clang++.
Wine harness is .temp/fuck-re-build/test_windows_history.exe, prefix
/tmp/waw-fuckre-prefix-fast, executable /tmp/waw-fuckre-wine/
wine-10.0-amd64-wow64/bin/wine. Run in the build directory so its DeleteFileA
does not affect the root historical DEBUG.txt.

Frame extensions follow the original groups: magic 0x33585445, count=1,
payload length=1048, six global words followed by 256 CRC words.
Old schema-2 frames without the extension remain decodable.
Readable HIND test is a portable synthetic frame; Win32 harness currently has
an Infantry object without a type pointer, so type=unavailable there is expected.

Verified native type accessors (vtable+0x88) are simple loads: Unit/Aircraft
instance+0x6C4, Infantry+0x6C0, Building+0x520. House ArrayIndex+0x30,
Type+0x34. Exact building GetCoords differs from base position and needs audit.
RNG 0x65C780 reads disabled byte+0; otherwise XORs table[index1] and table[index2],
stores at index1 and increments both indices modulo 250. The next result can
be derived from archived 1012 bytes without modifying the live scenario.
NoMPDEBUG event argument arrives in ECX (saved at 0x64DEB2);
MPDEBUG ECX is a player index and EDX is another argument: audit before reading.

Native CRC audit started: Abstract 0x410410 adds UniqueID+0x10 and byte+0x20.
Aircraft 0x41B610 calls Foot 0x4DBAD0, then fields 0x6C9/0x6D0/0x6D1/0x6D3.
Object 0x5F6250 has an NPSE jump at 0x5F6259 to 0xC4C3F3; do not audit only
the original straight-line body. Factory 0x4CA430 calls debug logger 0x4068E0
repeatedly and dereferences production object+0x58 before null checks, so blindly
calling all native checksummers per frame can cause log I/O and null faults.
SafeChecksummer in Ares/YRpp/Checksummer.h documents the original 12-byte
accumulator's out-of-bounds padding write; allocate guarded padding if invoking
audited native helper code in a test. Native report reuses the accumulator across
objects; verify cumulative seed/reset semantics rather than assuming each CRC
starts from zero.

Latest built candidate SHA256 f649703e9602d4badd549d4a39e57ec15082d83cfce664aef3c34eee6c62bf47.
Portable ring pressure test, readable HIND test and four Python tests passed.
Wine session 48175 completed with exit 0 on the next continuation: load,
100-frame capture, normal no-disk-I/O, mismatch dump/dedup and unload passed
for candidate f649703e9602d4badd549d4a39e57ec15082d83cfce664aef3c34eee6c62bf47
(retention + global extension). Root historical DEBUG.txt is untouched.
Subsequent NativeRng.h/readable RNG changes passed 5 Python tests including
actual-machine-code differential testing, plus portable C++ RNG/readability tests.
Build session 78221 completed successfully without deployment.

Next continuation adds offending-event capture. Candidate SHA256
12108d89f5fa6cec62a320015b9a8c645cb6eba15e336af93ccfa2b82c722757.
Portable test_sync_event.cpp passes packed field layout and truncation checks.
Wine session 49874 tests both callback register argument paths and register
preservation; poll before recompiling the in-use fixture. A later source edit
adds an unreadable-pointer case, which will require fixture rebuild after
session 49874 ends. Python test session 97416 checks decoding the metadata.
Session 97416 completed: all 5 Python tests passed, including signed event ID
and preservation in decoded JSON. Build and portable event tests also passed.
Runtime fixture session 49874 remained live at last poll; do not restart it
or replace its executable until it exits.

Locomotor investigation: ILocomotion interface is in Ares/YRpp/Interfaces.h,
class implementations in Ares/YRpp/*LocomotionClass.h (no Locomotor/ folder).
Report invokes stdcall getters at vtable+0xBC/+0xC0/+0xC4 on Foot+0x674.
Avoid treating every rdata triple of ret-4 functions as a vtable: scan produces
many shifted false positives. Need constructor/COM vtable evidence or audited
getter byte patterns before classifying and archiving external movement fields.

Current-facing increment: NativeFacing.h computes exact 32-bit DirStruct plus
native facing256 rounding and readable compass label. C++ overflow semantics
are explicit; Python and the compiled C++ helper were both differential-tested
against pinned EXE machine code via Unicorn for 1003 states (including signed
timer/angle/speed boundaries). Six Python tests and C++ readable test passed.
Latest compile session 10048 writes Fuck_RE.facing.dll (separate candidate to
avoid replacing the DLL still loaded by runtime session 49874).
At last inspection runtime PID 265894 was still alive; its DEBUG grew to
616343 bytes and ended mid CRC listing, consistent with ongoing slow I/O.
Do not mistake that truncated in-progress report for a completed dump or
restart while that specific process is still alive.

Motion increment: frame tail after native globals now optionally carries
magic 0x33434F4C, count, and six words per vehicle: object address, locomotor
interface address, valid mask, track number, track index, speed accumulator.
Readable output uses TrkNum/TrkInd/SpdAcc; decoder retains signed values and
None for invalid fields. Old frames without motion remain supported.
Audited getters: Drive 0x4B4C00/10/20; Ship 0x6A4230/40/50, bytes
8B4424048B40xxC20400 (xx=54/58/48). Defaults 0x4B6670/80/90 return -1.
Live code-byte verification refuses patched methods rather than guessing.
Portable test_locomotor.cpp tests fields, invalid pointers, unknown methods,
and mutated code rejection. Six Python tests and readable regression passed.
Compile session 4212 produces Fuck_RE.motion.dll, separate from the DLL
still in use by event smoke session 49874. Root DLL is not updated.
Next: validate this extension through the Windows fixture with synthetic
native getters/vehicle data and exact getter differential tests, then complete
remaining native checksum and player/navigation fields. Do not count partial
getter whitelist as full runtime coverage.

Motion verification continuation:
- tests/test_fuck_re_locomotor.py compares compiled C++ reader and signature
  checks against 9 actual EXE getters using Unicorn, 27 value cases and 9
  modified-code rejections. Passed.
- Event smoke session 49874 finally completed exit 0: both callback arguments
  and unchanged registers passed. Later source unreadable-pointer assertion
  was not in that binary; still needs rerun.
- test_windows_motion.cpp owns a dedicated 8-MiB .fixture section in its
  0x400000-based PE to provide native getter and global addresses safely.
  Initial VirtualAlloc attempts failed due Wine's existing low mappings;
  final fixture does not overwrite mappings belonging to another module.
- Built with -static -Wl,--image-base,0x400000, executable under
  /tmp/fuck-re-motion-smoke; uses copy of Fuck_RE.motion.dll. Session 47614
  passed: 40 complete frames, no normal disk writes, readable motion export.
  Independent decoder asserted every frame's exact track/index/speed and
  issues=0. This is synthetic runtime evidence, not a real-game parity result.
- Root production DLL still unchanged. Remaining full scope: native object
  checksums, full navigation/player/net metadata, all runtime type coverage,
  actual frame-phase coverage and live validation.

Checksum increment:
- NativeChecksum.h implements the verified native accumulator word/bool paths.
  tests/test_fuck_re_checksum.py compiles the actual C++ helper and compares
  all 12 state bytes after 509 operations against EXE 0x4A1D50/0x4A1CA0
  executed in Unicorn; passed. Low input byte is normalized for bool.
- Native 0x4A1DE0 pads the partial buffer but does not commit its projected
  return CRC; report printf receives the accumulator as 12 stack bytes and
  %08x prints the first word (committed Value), not GetValue projection.
  Reset is at category transitions (e.g. allocation at 0x64F361–0x64F383),
  not each object. Preserve cumulative seed/order.
- audit_checksums.py produces .temp/fuck-re-build/checksum-audit.json:
  69 vtable roots, 75 statically reachable functions. Follows conditional
  branches and NPSE jump islands, records unresolved indirect calls and
  direct logging/RNG calls. It is an inventory, not a side-effect proof.
- NativeChecksum is not yet connected as complete object checksum output.
  Next work must reconstruct object field sequences / referenced data from
  that inventory and compare them to native routines, including NPSE paths.
  Factory 0x4CA430 is the known logging path and must not be blindly called.
  Goal remains active; no root DLL deployment in this increment.

Object CRC integration increment:
- NativeChecksum adds short and string/buffer paths. Expanded 509-operation
  differential test against the EXE checks all 12 accumulator bytes; passed.
- NativeObjectChecksum.h implements complete native sequences for RTTI
  Side(28), ScriptType(27), TaskForce(33), SmudgeType(30), EMPulse(55),
  LightSource(54), including Abstract and AbstractType bases.
- tests/test_fuck_re_object_checksum.py runs compiled C++ and actual native
  functions for 20 objects per category (120 total), retaining accumulator
  across objects and resetting between categories. Compares all state bytes
  and verifies native routines do not modify synthetic object bytes.
  Unsupported/truncated input leaves accumulator unchanged. Passed.
- ReadableHistory emits native_crc category/index/value/cumulative=1 for
  supported categories. Once any member is unresolved, remaining CRCs in the
  category are unavailable (cannot pretend the cumulative prefix is known).
  This does not implement the other categories. Unit/Building/House and
  NPSE-sensitive objects remain major required work.
- C++ readable regression and both checksum Python suites passed.
  Compile session 5618 creates Fuck_RE.crc.dll without production deployment.
- These values follow pinned native algorithms; later runtime function patches
  still need explicit identity/coverage validation. Do not claim native parity
  for patched algorithms solely from a matching object vtable.

CRC expansion:
- Complete sequences added for Script(26) 0x6914E0, BulletType(9)
  0x46C560 and AnimType(5) 0x4289D0. Double fields are copied as 8 bytes
  through one buffer update, matching 0x4A1D90; not converted or rounded.
- Native object differential suite now covers 9 classes / 180 cumulative
  objects, and passes. These three extend the existing six, not replace them.
- test_readable_crc.cpp verifies real category/index output and propagation
  of unavailable after a missing member, so subsequent CRCs are never
  calculated with an invented cumulative prefix.
- Compile session 14954 builds latest Fuck_RE.crc.dll; production root DLL
  remains unchanged. Main Techno/House/object dependency sequences still pending.

Techno external-array increment:
- Audited Radio checksum 0x65AB10: object+0xE4 points to array, count+0xE8.
  Techno 0x70C270 uses arrays+0x444 and +0x45C with count+0x468, and
  array+0x474 with count+0x480. These are now captured for all four Techno
  classes by ExternalState.h, with count/address overflow/read-failure checks.
- Frame tail after motion: 0x33545845, block count, then address/byte-length/
  payload for each external array. Decoder preserves exact bytes; readable
  dump prints words in order. Includes null entries without normalization.
- Portable test_external_state passes normal arrays, invalid counts, overflow,
  failed reads. Five history Python tests and readable test pass; candidate
  Fuck_RE.external.dll compiled successfully via session 69546.
- This is a prerequisite, not complete Techno CRC. References may point to
  objects outside current native group capture; must resolve and archive their
  Fetch_ID/RTTI semantics. Native current frame and session mode are also
  inputs (0xA8ED84 / 0xA8B238), and Foot uses coordinate lengths with native
  floating conversions. Do not replace these with ad hoc pointer hashes.
- CRC class audit shows Techno base 0x70C270 -> Radio 0x65AB10 -> Mission
  0x5B3970 -> Object 0x5F6250 -> Abstract 0x410410. Unit 0x744640 adds
  type RTTI/Fetch_ID, optional 0x6C8 reference, and additional fields.
- Root DLL remains unchanged; full acceptance remains open.

Object/Mission shared CRC increment (2026-11-25):
- NativeBaseChecksum.h reconstructs ObjectClass 0x5F6250 and MissionClass
  0x5B3970 from archived bytes, explicit session mode/current frame and a
  reference-ID resolver. Includes NPSE 0xC4C3F3 conditional extra fields,
  null/non-null references and signed timer comparison with wrapping arithmetic.
- tests/test_fuck_re_base_checksum.py executes the actual pinned EXE routines
  including the NPSE island and native Fetch_ID 0x410220. Across 180 cumulative
  Object/Mission cases, sessions 0/3/5 and boundary timers, all 12 checksum
  state bytes match; object memory remains unchanged. Truncation/unresolved
  references preserve the previous accumulator and return unavailable. Passed.
- Native Fetch_ID receives secondary interface pointer object+4, reads +0xC,
  hence returns object+0x10. Runtime secondary vtable/method verification and
  capture of referenced identities remain necessary before using the resolver
  in production. Do not substitute arbitrary pointer hashes or guessed IDs.
- This helper is a shared prefix, NOT a complete Unit/Infantry/Building/Aircraft
  checksum and is not yet connected to report output. Derived CRC and reference
  archival work remains. Production root DLL has not been replaced.
- Earlier SessionType addition appends word 263 to global payload; decoder and
  readable output accept legacy 262-word and new 263-word payloads. CRC history
  remains words 6..261; SessionType is word 262.

Reference identity archival increment:
- ReferenceIdentity.h reads Fetch_ID and RTTI results without game calls. It
  verifies the actual secondary-interface getter bytes (8B4424048B400CC20400)
  and primary RTTI constant-return bytes (B8 imm32 C3) before accepting values.
  Invalid/modified/unreadable getters have independent unavailable bits.
- CaptureFrame now collects Object +0x30/+0x34 references and Radio +0xE4
  array members for four Techno classes, deduplicates/sorts addresses, and
  archives address/valid-mask/UID/RTTI in optional tail 0x33464552. References
  need not belong to any of the captured global object groups.
- Decoder exposes references with None for unavailable fields. ReadableHistory
  emits reference lines from archived values only. Failed identities increment
  frame issues. Legacy frames without this tail remain readable.
- Portable identity test passed valid/null/unreadable/modified-getter and
  overflow cases; 7 Python history tests passed including extension/truncation;
  readable HIND regression also checks both valid and unavailable reference
  output. Candidate Fuck_RE.references.dll builds with warnings as errors.
- Scope is intentionally explicit: this increment supplies only the audited
  Object/Radio references. Other Techno/Foot/type references and complete
  derived CRC sequences remain unfinished; no claim of full native parity.
  New capture path still needs a Windows fixture/live-game validation.
  Root DLL and historical DEBUG remain unchanged.
