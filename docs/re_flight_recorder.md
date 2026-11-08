# RE 因果追踪原型（2026-10-27）

2026-11-08 后续：[实际生产指令写入与停止录制修正](re_production_writes_20261108.md)。启动器目前冻结后保留探针至游戏退出，避免已复现的运行中卸载异常；九类写入、工厂代际、位宽语义已加入。最新真实生产报告及两份 ZIP：debug/re-production-writes-final-20261108/。仅覆盖所选路径，不宣称通用根因诊断完成。

最新实测：已完成 [双进程生产链验证](re_production_live_validation_20261108.md)，含生产/暂停/恢复/取消/再次生产及完成待放置。两份真实 ZIP 和报告在 debug/re-production-live-20261108/；2,406 个共同 CRC 帧一致。这不是自然 RE 复现，具体写入根因和完整生命周期仍未解决。下述“真实双端生产未完成”为较早进度。

最新承接（2026-11-08）：[生产命令、函数调用和字段变化报告](re_production_continuation_20261108.md)。保留下述新探针/滚动方案，新增跨端调用关联与新版开发 EXE；通用根因和真实双端生产验证仍未完成。

## 滚动记录与生产操作补充（2026-11-08）

本节覆盖下文旧版本的容量与覆盖描述。默认 profile 为 `359-rng-crc-events-v13-production`，仍是需每名玩家勾选的实验采集功能。

### 256 MiB 不再是停止录制阈值

记录按先进先出滚动保留：默认 220 MiB 用于最近详细事件、32 MiB 用于较长时间的 CRC/生产调用摘要、4 MiB 用于初始化证据。详细区满后删除最早分段并继续写入，摘要区独立轮换，初始化区满后明确计数省略记录。保留时长由事件量决定，不保证固定秒数；不会为了只保留最后 1 秒而主动丢掉仍在容量内的历史。早期状态差异可能在稍后才暴露，因此不能断言前 5 分钟一定无关。

采集中先写入 `detail-segments/`、`summary-segments/`；收尾合并为 `events.jsonl`、`summary.jsonl`，另有 `initialization.jsonl`。清单记录首尾序号/帧、淘汰数、超大记录省略数和已发布文件。合并成功前保留源分段，因此合并时临时磁盘占用会超过 256 MiB；清单、附件、ZIP 也不计入这项记录预算。启动器被直接结束时分段仍可能存在，但目前没有自动恢复未完成分段的导入功能。

### 增加哪些线索

- 在已审计 EXE359 上采集 DemandProduction、SetObject、Suspend、Unsuspend、AbandonProduction、CompletedProduction、StartProduction、RemoveOneFromQueue 的前后状态，包括工厂对象、生产队列、进度、余额、所属方及暂停状态。
- 补充自动装载入口、配置查询返回和出口，以及取消生产时的输入队列容量判断。该判断不等于操作已成功发送或执行。
- 正确识别当前 EXE 的 `0x26 ProduceBulk` 批量生产参数。对未解析操作保留原始参数字节差异，明确标识语义未知。
- 分析器列出保留窗口内的操作/生产观察差异，默认展示上限 2000 项并显示总数与省略数；不再只给这两类记录的第一个差异。跨端按帧内顺序对齐，插入/缺失会造成后续错位；对象 ID 仍是候选身份。
- 单独比较摘要中的 CRC，可提示详细窗口之前已经存在差异；不能借此还原被淘汰的事件。初始化文件保留供追查，不代表被淘汰后的 RNG 链已自动补全。
- 等目标游戏退出后收集本次启动以来变化的 SYNC、except、Syringe 和 DEBUG 文件，再生成诊断包。录制异常但已有有效清单和已收尾事件文件时也保留失败诊断包。文件变化本身不是同一事故归属的充分证明。

### 明确限制与验证

这不是全部游戏状态、全部内存写入、全部对象生命周期或全部网络行为的记录。默认仍未打开高开销的对象 CRC/伤害实验路径；生产队列快照最多 512 项，截断会标记。游戏内待提取队列仍为 65536 条，满后会丢弃新记录并计数；外部每约 0.1 秒提取，突然进程死亡仍可能损失最后尚未取出的记录。256 MiB 磁盘滚动不能解决这些采集链路限制。

自动验证覆盖容量轮换、近期尾部保留、初始化保留、早期 CRC 摘要、未知参数差异、生产回调模拟与失败后打包。独立游戏副本短时实测见 `RE/1108/analysis/rolling_production_runtime.json`：启动/挂接/停止成功，观察到模拟帧，丢记录和探针错误为 0，没有 Syringe 异常；这次没有执行真实购买/取消操作，也没有多人 CRC，不能替代跨机器联机生产场景和长局性能测量。

本轮最终回归：`conda run -n waw2 python -m pytest -q tests -k re_`，369 项通过、198 项未选中；两份探针 JavaScript 语法检查、分析器/记录器直接脚本入口及 `git diff --check` 通过。测试输出另有现有 UI 的无效转义序列警告。

本轮修改源码及打包资源声明，未重新构建或替换正式启动器 EXE、gamemd.exe、Syringe.exe 或 MIX。下一次排查需同局各端使用同一新版采集器并启用记录。仍未确诊 `docs/RE/1108` 的最初失步原因。

## 正常单实例早期采集门验证（2026-10-31）

`tools/re_start_gate.cpp` 现在可用 `WAW_RE_CAPTURE_ONLY` 编译：仅声明 `0x52BA60` 初始化等待 Hook，不包含用于本机双开的 `0x6BBE56` 单实例检查跳过 Hook。`build_gate(game_dir, capture_only=True, output_directory=build_dir)` 将 DLL 编译到指定目录，先审计 EXE359 和目标指令字节。编译出的 `WawReCaptureGate.dll` 在 PE `.syhks00` 中只有一个 `0x52BA60/5` 声明，导出只有 `WawReGate`。不要将双开实验版 `WawReGate.dll` 用于正常联机。

单人隔离副本 `D:/wenjian/moxing/qt5/waw-re-validation-20261031-capture-gate` 已通过实际 Syringe + EXE359 验证，摘要为 `debug/re-capture-gate-runtime.json`。初始化等待获得确认后放行，记录从 frame 0 开始，32,439 条事件，`dropped=0`、`probe_errors=0`，观察帧 0..9，未出现 Syringe 异常，自有进程全部结束。单人路径没有多人 CRC。该结果证明采集版门可以用于单实例的早期挂接，尚未证明正常多人启动、运行开销或长期稳定性。

## 多人房间显式采集入口（开发中）

多人房间下方新增“记录 RE”勾选框，每名玩家需自行勾选。启动器以房间 `game_id` 作为共同 `match_id`，用本机玩家 ID 派生不含姓名的唯一记录 ID，人数取本局真人玩家数。勾选后，启动前审计 EXE359，校验随启动器提供的 `WawReCaptureGate.dll` SHA-256，将其临时安装到游戏目录，给 Syringe 子进程传随机 gate token；后台识别这个 Syringe 创建的 `gamemd.exe`，等待 `0x52BA60`，先安装 Frida 探针再放行。失配或游戏结束后，每端在 `doc/re-captures/<随机目录>/` 保存 `capture/`、`player-*.zip` 和 `result.json`。房主可在“RE 记录分析”中导入所有玩家 ZIP。未勾选走原启动流程。

这个入口目前是显式实验功能，不能视作已完成的日常生产采集：尚未在两台物理机器或正常多人房间端到端验证，也未完成长局性能测量。只有勾选并且 `result.json` 显示采集成功、各端 `manifest.json` 的 `match_id`/EXE 哈希一致且无丢记录，才可比较事件链。gate 最长等待 30 秒，挂接失败会留下失败状态并尝试放行，不能把失败局的 SYNC 解释成已有完整事前记录。ZIP 需要玩家交给房主，房间协议目前不传输大文件。发布版启动器还需独立构建与验证；源码环境须用 `waw2`。

## 目录版 EXE 演示构建（2026-10-31）

用 `conda run -n waw2 pyinstaller --noconfirm WAWlauncher.spec --distpath debug/re-launcher-dist --workpath debug/re-launcher-build` 成功构建目录版，入口为 `debug/re-launcher-dist/StartGame/StartGame.exe`。包内已检查到 `frida/_frida.pyd`、`tools/re_flight_probe.js`、`WawReCaptureGate.dll` 及 v6 两份玩家 ZIP；gate SHA-256 为 `472faded7f69db281bb09c563a8e23ca5f518f128804a801a3924e7a73521ef4`。以 `--waw-re-diagnose` 启动后窗口保持运行。尚未在 GUI 中点击演示分析按钮，也没有把此目录版复制到正式发布位置；因此它是开发验收构建，不是已发布升级。

## 恢复后续作（2026-10-28）

新增初始化证据健壮性校验：非法seed/table不会让报告生成崩溃；返回明确缺口。tools/inspect_np2_seed.py输出当前NP2的Seed/Settings读取候选和游戏seed全局地址表，证据见 docs/np2-seed-candidates.json。这些是线性扫描候选，不是根因或完整写入链。

昨晚的双端实验是受控验证，不是对日常RE成因的判断。seed只是一条可验证、也可排除的链；日常诊断仍应优先看首个CRC差异之前的事件、对象贡献、分支和字段写入。采集器现在还记录gamemd 0x52FDF4对A8ED94的一个已审计覆盖写入（写前与下一条指令确认），其余A8ED94 XREF暂未覆盖。

## 暂停状态与最新验证（2026-10-28）

用户要求暂停，当前实验已结束。完整恢复入口见docs/rea_diagnosis_continuation.md顶部。

本轮真实双端受控实验将第二端seed加1：触发失配，两端生成SYNC文件；第0帧起CRC不同。新增离线模型按EXE359原始指令重算250项随机状态，已将差异追到不同的初始化seed实参，并核实复制和首次使用链条。Unicorn原机器码32个种子核对全部吻合，91项自动测试通过。

恢复两端seed一致另开对照后，713个共同帧CRC一致且无SYNC文件。两次运行GameID及DLL构建身份等仍有差异，不能声称严格唯一变量跨运行反转。证据为docs/re-probe-pair-seed1.json、-seed1-analysis.json、-seed-restored.json及re-rng-model-validation.json。

这是人为受控失配的验证，不是历史RE根因结论。分析器仍不确诊通用根因；当前NP2如何读取/写入seed、对局中途原因、跨机器验证、生产采集和启动器集成仍未完成。损坏日志输入的安全降级也有明确待修项，详见交接。

## 双客户端联机验证（最新，覆盖旧单机限制）

tools/test_re_probe_pair.py已在本机两个隔离副本运行真实联机：共同第0～688帧共689次CRC一致；两端57289/57327行，零报告丢弃/探针错误、正常stopped。初始化seed585333145经临时状态复制到Scenario并与首用吻合，跨端首用表相同。证据：docs/re-probe-pair-b.json、docs/re-probe-pair-b-analysis.json、docs/re-probe-pair-b-initialization.json。

运行示例（workspace必须不存在，复制两个完整资源目录约6GB，仅开发验证）：

    conda run -n waw2 python -m tools.test_re_probe_pair --workspace D:/waw-re-pair-new --seconds 45 --output docs/re-probe-pair-new.json

使用127.0.0.1、不同UDP端口、已有spawn生成器、原生放行确认与双端barrier。诊断DLL仅在环境WAW_RE_LOCAL_PAIR=1时跳过6BBE56单实例互斥检查；不改原始EXE。gate新增Accepted/Expired确认，超时不算成功。首次失败a与成功b均保留，详见续作记录。

这是正常同步对照，不是RE根因复现。尚无跨机器验证、真实玩家操作覆盖、受控分歧回溯/修复闭环或生产C++采集器；root_cause_confirmed仍false。88项自动测试通过，不能代替这些缺失验证。

## 真实游戏启动验证与初始化等待点（2026-10-27，最新）

本节覆盖下方“尚无真实游戏模拟验证”的旧状态；profile仍为v10。已通过真实359、实际Syringe.exe和CnCNet-Spawner-NP2.dll完成本机单人加AI的短时模拟采集。没有完成多人联机RE复现或性能对照，不能提升为根因确诊。

新增 tools/test_re_probe_game.py：先审计EXE，只接受PlayerCount=1且无Other玩家段的现有配置；复制资源到明确指定的新目录，使用启动器同样的 shell 命令 Syringe.exe "gamemd.exe" -SPAWN -LOG。游戏设置只在副本中调整为静音、小窗口和受限速度。原目录不运行、不修改，结束只杀掉本次创建的进程树。当前目录已有扩展164个静态声明hook与记录器37个预检窗没有重叠；此结论不覆盖扩展任意动态补丁。

实际验证改变了两项设计：

- 普通轮询附加太晚：probe2采43681行，首用索引已为9/112，没有初始化记录。开始帧为0不能证明初始化已完整采到。首轮副本还发生4F4792访问异常，未附加探针的baseline也发生同样异常；不能归咎于探针。修复副本INI保存方式（保留原有字节/大小写/注释）并补齐资源后，baseline2完成地图/单位初始化且无Syringe异常；未进一步单独归因哪项副本变更解决异常。
- 新诊断启动等待点：tools/re_start_gate.cpp编译x86 WawReGate.dll，仅放入测试副本，由Syringe在0x52BA60调用。以随机token命名的Windows事件通知就绪，最多等待30秒；Python在探针安装、manifest及events文件创建后通过record(...,on_ready=...)放行。回调不改模拟字段，超时放行防止永久挂起；这不覆盖该位置之前的启动路径，也未独立采样超时竞态。因此还不是生产版保证。未把DLL放入原游戏目录、未修改主启动按钮。

权威成功记录为 docs/re-probe-game-gated3.json 和 docs/re-probe-game-gated3-analysis.json。20秒观察，模拟帧0..79，37683行，5对初始化、2对Scenario复制、7708 RNG转移、29960范围结果。reported dropped=0/errors=0，离线配对/连续性检查无问题，Syringe无异常，manifest=stopped，自有进程均已结束。最后一次临时初始化seed=10670859（此次运行值，非固定预设），来源gamemd.exe+0x12FE1C，复制前后#11/#12，首用#15的完整状态与之吻合，i=0/j=103。这是实际运行的初始化来源证据，不是RE根因。

本单机路径没有main CRC事件；验证工具已用所有观察事件的frame判断模拟是否推进，状态为simulation-frames-observed-no-crc。旧probe2/gated结果的no-simulation-observed只代表没有CRC，不能解读成游戏未运行。旧baseline把异常弹窗存活误记为baseline-process-alive，已修复为检查Syringe异常记录；旧结果保留作失败证据。

gated2实测暴露Windows WinError5：manifest原子替换遭短暂占用，未正常结束，离线检测到计数不符。已对WinError5/32/33做8次有界重试，其他错误立即失败；不删除旧manifest、不伪造成功。gated3复测通过。新增capture_scope=local-validation和participants=1，分析器拒绝把这种目录当作多人对局。旧两次试验participants=2只是历史工具元数据，不能拿来证明两人采集。

运行示例：conda run -n waw2 python tools/test_re_probe_game.py --clone D:/path/to/new-isolated-directory --early --seconds 20 --output docs/new-local-result.json。需要x86 MSVC、waw2已有Frida；会复制约数GB游戏资源，短暂显示游戏窗口。该工具是本机验证入口，非让玩家每局复制资源的最终产品。测试目录保留在 D:/wenjian/moxing/qt5/waw-re-validation-20261027-*，未自动删除。

当前85项回归测试通过（含新增tests/test_re_startup.py）。下一步是多人可重复本地/多机对局、CRC路径及采集开销对照、同局各端早期握手与自动收集。C++目前只实现小型启动等待点，采集主层仍为Frida JS/Python，不能称作生产C++记录器。

## 当前版本 v10：种子初始化与整块复制来源

当前 profile=359-rng-crc-events-v10；以下 v9 及更早段落为历史。本轮通过现有 Ghidra 工程只读导出调用关系，再用当前 EXE 连续指令独立校验。REA MCP 的 Ghidra provider 仍未配置，复用了 D:/Application/REA-Infantry 的已安装 Ghidra/JDK，没有改写 MCP 配置或 rea 子模块。

关键发现：0x52FC2D 路径先调用 0x65C6D0 在栈上初始化临时 RNG，再用 REP MOVSD 复制 0xFD 个 DWORD（1012 字节）到 [0xA8B230]+0x218。两处 Scenario 复制指令为 0x52FE31/0x52FE80；其初始化调用为 0x52FE17/0x52FE66，种子从 0xA8ED94 读取。另两次调用复制到全局非 Scenario RNG 0x886B88。仅筛选 ECX==当前 Scenario.Random 的构造探针会漏掉临时初始化。

此外 0x52BA8D 先调用 Scenario 构造 0x6832C0，0x52BA94 才写入全局指针；构造内部 0x6832CF 用 seed=0 初始化成员。该顺序说明不能要求初始化时全局指针已经指向新对象。0x683560 路径也含成员初始化，业务用途尚不单凭地址命名确诊。Ghidra 报告见 rng-initialization-ghidra.txt，导出脚本 tools/TraceRngInitialization.java 校验程序 SHA-256，并以 readOnly/noanalysis 运行；报告不是运行时证据，数据库推断引用可能不完整。

新增 rng-init-before/after 记录所有观察到的初始化调用的 seed、caller、目标本机地址及返回状态；不读取未初始化的旧对象内存。两处已验证 Scenario 复制增加 rng-copy-before/after，采源表和目标写后表并检查寄存器完成状态。复制前探针位于 0x52FE2C/0x52FE7B 的 MOV ECX,0xFD，写后位于 0x52FE33/0x52FE82，避免把两个挂钩放在仅相隔2字节的 REP 指令两侧。当前默认31窗口，--objects为37。

离线报告把“最近观察到的初始化结果 → 临时复制源 → 复制后目标 → 首次使用快照”连接起来，每一步比较完整状态。只按本机地址找候选，保留调用序号、调用者和种子；不同客户端地址不互相比较。最近初始化结果不匹配复制源时明确显示中间证据缺口，不退回更旧的匹配记录。相同内容不证明中间没有写入或地址复用，所有根因结论仍未确诊。

验证：78项pytest通过；自有x86夹具在Scenario全局为空时初始化临时对象，随后复制到正式状态，实测27事件、原函数输出不变、reported dropped/errors均为0，实际输出也通过离线关联验证。完整证据为 re-probe-runtime-test.json（仅夹具，非真实游戏）。实际359新建但未resume的映像37窗口安装/还原通过，见 re-probe-image-test.json，子进程已结束。两份报告的probe哈希均为 f24bf5d85436044124973b5c47682125a1f5e54a9464b4fdedcd4ef6879ab50a。静态审计2519指令、36观察点。

仍未完成真实启动器注入后的兼容性、模拟性能、联机复现、种子全局上游写入原因、读档/原地重置覆盖、对象生命周期和生产C++层。不要把这次夹具的“链条吻合”称为真实RE根因；旧ZIP也不能证明这些路径造成过其中某次RE。

## 当前入口：v9 随机状态起点与离线诊断窗口

当前 profile 为 359-rng-crc-events-v9；下方 v8 及更早段落保留为历史，不能用旧段落中的“当前版本”判断实际代码。

本轮推进的因果证据是：在第一次观察到 Scenario RNG 使用时，读取禁用标志、两项索引和完整 250 DWORD 状态表，以 rng-state 事件保存；后续 rng 用 state_seq/state_epoch 关联起点。由此可发现第一对被使用的槽位相同、但尚未使用的其他槽位已不同的情况，以及首次快照后未被已记录 XOR 转移解释的改写。快照在游戏回调内取得，避免从控制线程随意采样；它仍不是多线程原子快照，更不是原始种子或构造状态。

观察到 Scenario RNG 地址变化或使用时帧号倒退，会建立新快照和新 epoch；分析器对多 epoch 降级，不把两段历史拼成单局。相同地址原地重置、从未采到的状态写入、对象生命周期、读档及并发路径仍没有完整覆盖。连续性发现缺口时不能继续报告完整执行定位。首次状态不同不单独构成根因或执行分叉确诊。

### 可以运行的入口

- 独立窗口：根目录 RE_Diagnose_GUI.cmd，或 conda run -n waw2 python -m launcher_lib.ui.re_diagnosis。
- 启动器参数：conda run -n waw2 python WAWlauncher.py --waw-re-diagnose。参数在正常主界面初始化之前路由。
- 命令行：RE_Diagnose.cmd <玩家0记录目录> <玩家1记录目录> --output <新报告目录>。也可运行 conda run -n waw2 python -m tools.re_diagnose。
- Python API：tools.re_diagnose.analyze_to_report(client_directories, new_output_directory)。Qt 中应从工作线程调用；现有窗口已通过 QThread 调用。
- 返回/产物：report.html、analysis.json、sources.json；sources 保存输入哈希，分析期间输入改变则拒绝发布。报告 HTML 转义外部文本，不加载外部脚本。

所有玩家须在模拟开始之前各自采集，使用同一 match ID、不同 client ID 和正确 participants。示例格式（PID 需替换为实际游戏进程）：conda run -n waw2 python tools/record_re_flight.py --pid 1234 --match agreed-match-id --client player0 --participants 4 --output debug/re-capture/player0。每个输出目录必须是新目录。--objects 可增加前三个 CRC 对象集合记录，但成本更高，尚未完成联机性能验证。之后将各方目录交给离线窗口；当前没有自动传输或全体客户端一键采集。

只在弹窗后启动分析程序无法补回先前未记录的函数执行。当前窗口需要每个玩家的 manifest.json 与 events.jsonl；根目录 SYNC 和历史 ZIP 是线索材料，不能直接代替运行记录。此次未添加启动器主界面按钮，也未重建或验证打包 EXE；冻结程序参数路由只完成源码和单元验证。

### 本轮验证及边界

- 73 项 pytest 通过，含随机快照、首次调用与快照上下文校验、已有 RE 分析、控制器、事件载荷、写入关联、Qt 工作线程及既有 helper 测试。命令：conda run -n waw2 python -m pytest tests/test_re_rng_evidence.py tests/test_re_flight.py tests/test_re_flight_controller.py tests/test_re_event_payload.py tests/test_re_field_writes.py tests/test_re_diagnose.py tests/test_helper_process.py -q。
- tools/test_re_probe_runtime.py 在自有编译 x86 夹具中捕获 23 条事件，包括完整首用快照和所有 RNG 的起点关联；原函数输出 RESULT 3 6 123 4 5 12 8；报告 dropped=0、errors=0。这是采集机制验证，不是游戏根因复现。
- tools/test_re_probe_image.py --objects 对新建且从未 resume 的实际 359 进程校验 32 个窗口，安装并卸载探针，全部原始字节恢复，最终结束自有子进程。结果见 docs/re-probe-image-test.json，probe SHA-256 为 bd85fdd3b50da3b6fbcde8c094031d442a9a3e41004094e9564be2c49383fd0d。没有执行模拟、注入启动器扩展 DLL 或测量每帧开销。安装耗时不能当作运行性能。
- Windows 原生 Qt 平台已渲染检查诊断窗口，中文及按钮可见。此前 offscreen 平台截图未显示文字，不能作为视觉验证；原生截图存放在本机临时目录 waw-re-dialog-native-review.png。HTML 内容与转义测试通过，尚未完成浏览器视觉审阅。

仍须完成：真实启动器初始化后的挂钩兼容与开销；初始化/重置/读档来源；通用对象生命周期与更多状态写入；多端同局采集与汇总；真实 RE 受控复现和修复验证；最终 x86 C++ 低开销采集层及启动器按钮。root_cause_confirmed 继续为 false；总体目标未完成。

## v8 增量：写入函数的调用者与入口条件（当前版本）

当前 profile=359-rng-crc-events-v8。GoOnline(0x452260)、GoOffline(0x452360) 新增 writer-enter/leave，记录调用者模块/RVA、候选地址/ID/虚表、入口字段、返回时 HasPower 和观察到的写入次数。field-write-before 通过 writer_seq 关联该调用；两个 Temporal 函数的第一条指令就是写入，直接从入口原始栈顶读取返回地址。入口与写入对象不一致会报探针错误，不静默关联。

已验证的入口条件：GoOnline 只有 HasPower==0 且对象+0x504==0 才到达本次写入；GoOffline 只有 HasPower!=0 且（type+0xEE4 的有符号值>0 或 type+0x1573!=0）才到达写入。entry_guard 根据入口快照和文件指令解释这些条件，不等同于独立记录每次分支命中。+0x504 的业务身份尚未核实，保留原偏移名称；不把指针数值当跨端状态。字段在入口后被并发修改或函数被补丁改写仍可能使推断失效。

验证：52 项分析/控制器测试通过，独立 x86 Frida 夹具捕获22条记录，验证 writer entry→写前/写后→writer leave→工厂消费的关联和调用来源；零报告丢弃/错误。预检窗口26/32。本轮检查未发现运行中的 gamemd 进程，未执行真实游戏兼容性/多人联机测试。四条路径覆盖有限、生命周期未独立追踪，仍不得宣称普适根因诊断完成。

## v7 增量：电力字段的写入来源（当前版本）

当前 profile=359-rng-crc-events-v7。新增四条 HasPower(+0x660) 写入路径的前后成对采样：DisableTemporal 0x4521C0/0x4521C7、EnableTemporal 0x452210/0x452217、GoOnline 0x452287/0x45228D、GoOffline 0x452393/0x45239A。函数名称由本地 BuildingClass.h 提供，当前 EXE 连续指令验证实际字段写入。前事件保存旧值、拟写入值、地址、候选 ID/虚表和活动事件；后事件在紧随 store 的指令前读取实际值，不能以拟写入值代替确认。

factory_boundary.preceding_writes 对 power-state-660 回查消费点之前最后一次已确认写入，使用本客户端地址+候选 ID+虚表关联；不同客户端地址绝不直接比较。报告包含写入函数/位置、旧值、确认值、消费值、证据序号和活动命令上下文。若最后确认值不等于消费值，会显示 matches_consumer=false，说明中间还有未解释的变化。无写入记录表示覆盖不足，不表示没有写入。对象销毁/地址复用仍未独立跟踪，故这些关联仍不能单独确认根因。

范围限制：构造函数 0x43B882 初始化为1、0x44FC49 更新路径写1只由位移候选搜索发现，尚未加入当前写入采集；不能把候选字节匹配当作完整指令/调用路径证明。读档、批量内存写入、扩展模块和其他遗漏写入仍可能改变字段。当前四条写入函数的上游调用者与条件也未全部追踪。

验证：47 项分析/控制器测试通过。独立 x86 Frida 夹具实际将 +0x660 从1写0，记录写前/写后，再采到工厂过滤输入0并返回null；共20条记录，零报告丢弃/错误。该夹具只验证采集机械行为，不是游戏根因重现。默认预检24个窗口、--objects为30；静态审计2303条指令、32个观察点。仍未完成真实多人联机验证、生产C++层和启动器按钮。

## v6 增量：工厂筛选输入（当前版本）

当前 profile=359-rng-crc-events-v6。本轮核实了此前称作生产资格检查的虚表 +0x94：UnitType、BuildingType、InfantryType、AircraftType 的构造函数均写入对应主虚表，而四张表该槽均指向 0x5F7900。结合本地 ObjectTypeClass.h 和函数遍历 house 建筑列表、返回候选建筑指针的机器码，可将它识别为 FindFactory；返回值是工厂指针/空指针，不是单纯的布尔资格值。tools/audit_factory_path.py 可重建 docs/factory-path-audit.json，保存构造前缀、虚表槽和完整 0x5F7900..0x5F7A8C 线性指令窗口，未执行游戏。

记录器仅详细观察来自 0x4FA438 生产调用的 FindFactory。factory-enter/leave 关联调用前 input_seq，factory-check 记录候选 ID/虚表、列表序号及七项过滤输入：候选 +0x81 状态；建筑类型 +0xEB8 与请求类型比较；候选 +0x660 电力状态；虚方法 +0x184 返回值与 0x13 比较；候选 +0xB4 与 0x13 比较；0x4F7870 返回值是否有符号 <=0；两项 owner mask 是否没有交集。具体字段业务命名有本地头文件支持但并非全部独立核实，日志优先保留偏移和实际操作数。每次调用都有栈标记，未追踪的递归 FindFactory 不会继承外层生产上下文。

factory_boundary 区分过滤输入不同与遍历/对象身份不同；校验上下文、input_seq 和过滤谓词。rejects_candidate 是按已验证指令计算的预测，不是对跳转命中的独立记录。七个点尚未覆盖占用、海军类型、主工厂优先选择等后续分支，也没有记录写入这些字段的全部函数。候选 ID 生命周期仍需验证，不能由一次字段差异直接认定根因。

验证：39 项离线/控制器测试通过；独立 x86 Frida 夹具捕获 18 条记录，验证工厂进入、字段操作数、预测排除、实际空返回和调用关联；零报告丢弃/错误。夹具的外层分支仍使用独立合成返回值测试，并非游戏业务复刻。预检窗口默认 16、--objects 为 22。静态主审计 2185 条指令、28 个观察点。没有真实多人联机验证，C++ 采集层和启动器按钮仍未完成。

## v5 增量：有效命令参数与分支输入（当前版本）

当前 profile 为 359-rng-crc-events-v5。新增 tools/re_event_payload.py，限精确 EXE 哈希和支持的 profile，解码 Place、Produce、Suspend、Abandon、SellCell、AbandonAll 的已验证读取字段。生产类读取 abstract type、type index、naval 非零布尔值；Place 增加两项 16 位格坐标。忽略未使用尾部和布尔值的非规范表示。字段的业务命名来自本地 YRpp，字段偏移/宽度则由当前 EXE 构造与分发代码核实；类型索引仍依赖各端有效配置一致，不能当作跨配置的全局对象身份。

重要发现：359 的 Produce 分发 0x4C711B 已是 JMP 0xB9EE80，扩展代码在 0xB9EE97 调用 0x4FA350。生产函数在 0x4FA438 调用 type 对象的虚表 +0x94，0x4FA43E 测试返回 EAX，0x4FA445 按零/非零决定后续路径。该路径是已验证的静态控制流，不是历史 RE 根因结论。

新增 0x4FA42A 调用前观察与 0x4FA43E 返回后观察：记录调用前虚表目标模块/RVA，以 input_seq 配对返回值；event_branch_boundary 展示已解码命令相同而分支谓词不同的证据。事件嵌套和全局 dispatch ordinal 用于防止不同次重复命令被错误配对。next_path 是由已验证代码和输入预测的路径，不是单独采到的分支命中；并发改写虚表、内存补丁或未观测重入仍是局限。

静态审计现为 2052 条指令、20 个观察点，额外保存 46 项原生事件分发表并核验支持类型的目标。默认预检 8 个 hook 窗口，--objects 模式为 14 个。独立 x86 夹具验证调用前采样/返回配对，捕获 15 条记录，零报告丢弃/错误。采集和离线逻辑仍是开发原型；真实 359 多人联机、配置身份、对象首次写入和通用根因闭环尚未完成。

## v4 增量：指令执行上下文

v4 引入并由 v5 保留：原生事件执行入口 0x4C6CB0 的进入/返回记录。不同 profile 不能混用。匹配 EXE 的入口从 ECX 取得事件地址，并按类型和 house 分发；新增窗口连续解码到 0x4C6CD7。v4 默认校验 6 个 hook 窗口，--objects 模式校验 12 个，全部预检通过后才安装。

记录 type、house、事件帧、实际执行帧、来源模块/RVA 和 104 字节原始载荷；原始载荷包含可能未使用的字节，不能整块比较并当作命令语义差异。按线程维护嵌套事件栈，RNG、范围结果、CRC 和对象输入关联本机 event_seq。分析器输出 event_boundary 及 RNG 差异的 event_contexts，校验上下文链接和返回顺序，并排除第一处 CRC 差异之后的事件。不同客户端的本机 seq 不作身份相等条件。调用嵌套只能证明某次调用发生在该指令内部，仍不能证明该指令就是根因。

模块磁盘哈希在安装 hook 前完成，避免挂钩后长时间不排空队列；启动时路径/基址/大小变化的模块不沿用旧哈希。它仍不能证明磁盘文件与全部已加载代码一致，也不覆盖后续模块加载。人工停止与失配冻结分别标记，最后一个 stop 批次中的失配不会被覆盖成普通停止；大小上限仍优先标为不完整。

验证：25 项分析/控制器测试通过；独立 x86 进程运行真实 Frida hooks，捕获 13 条记录，验证两层指令嵌套、范围随机调用归属、返回后 RNG 脱离指令上下文、对象贡献和失配冻结。返回值/状态推进符合预期，报告零丢弃、零探针错误。此实验没有运行游戏，不证明真实 359 多人联机兼容性或开销。下一步仍需追命令入队来源、类型相关有效载荷及对象字段写入者，并完成 C++ 采集层和启动器集成。

## v3 增量：对象输入与范围随机数

v3 引入并由 v4 保留：基础采集增加 RandomRanged 入口 0x65C7E0 及其内部状态写入前 0x65C84B；该函数内联 XOR 状态推进，不经过 Random() 入口，故旧版仅监控 Random() 并不覆盖全部常用随机数消耗。记录范围参数、外层调用来源、每次尝试的原始 XOR 结果以及最终范围结果。初始化、读档和其他直接写入仍未覆盖，不能假定记录完整。

采集命令增加 --objects 可选项；所有客户端须选同一模式。它在主 CRC 的前三个集合中记录对象输入（候选 UniqueID +0x10、vtable 模块/RVA、坐标 +0x9C/+0xA0/+0xA4）、遍历索引、CRC 调用序号以及写回前后值。对象 ID 命名来自本地 YRpp，构造函数字节确认 +0x10 初始化，但跨客户端生命周期身份仍需验证。没有主动调用对象虚函数。

分析器用 contribution = new_crc - ROL32(old_crc,1)（模 2^32）剥离前序对象累加器差异；对象身份/顺序不同先报告顺序问题，不能比较为同一对象坐标变化。坐标与贡献不同仍不证明坐标写入者；朝向等其他输入也会影响贡献，需继续追踪。只覆盖前三个集合，尚未覆盖后续层集合与字段写入。

random_state_continuity 基于已见过的槽位、索引与 XOR 结果寻找无法由记录内调用解释的状态改变，输出前次/当前证据序号；可能是初始化/重置、遗漏调用、并发写入或采集问题，不能直接声称内存损坏或某个函数致因。

新增对象贡献、顺序、继承差异、输入关联和 RNG 连续性测试，离线测试总数 17。合成 x86 测试扩大到对象输入/贡献、内联范围 RNG 参数/结果；实测结果见工具执行记录。真实多人游戏兼容性和性能仍未验证，C++ 采集层仍未完成。

## 最终目标与技术选择

每位玩家开局时由启动器自动启用同版本记录器，失配时保全事前记录；任意一端通过“分析本局 RE”汇总同一 match_id 的诊断包。报告要将最早字段分叉连接到函数、不同输入/分支、写入者与修复实验。自动汇总和按钮尚未实现，当前手工收集各端目录。旧 SYNC 无法恢复未记录的执行历史，但可作为筛选与回归语料。

生产采集层拟用 x86 C++：游戏线程只向有界缓冲写固定长度事件，独立线程/进程落盘；保存寄存器、标志和浮点环境，计数并报告溢出。Python 负责版本检查、生命周期、证据打包、跨端分析与 Qt 界面。C++ DLL 尚未实现。

本轮是 Python + Frida JavaScript callbacks 开发原型，用于验证采样点，不是已完成的低开销生产采集。不能使用每两秒轮询替代逐帧事件。仅录命令也不能保证重现：还需要初始状态、实际执行帧/顺序和影响模拟的外部输入；完整指令/内存录制的开销尚未测量。

## 可执行入口

依赖在 waw2 中：frida、psutil、pefile、capstone。本轮已安装 Frida 17.24.3，尚未加入启动器发布包。

所有玩家在模拟前选定本机 gamemd PID；match 必须一致，client 唯一，participants 是总人数，output 是不存在的新目录。以下 1234 为替换用的 PID 示例：

    conda run -n waw2 python tools/record_re_flight.py --pid 1234 --match test-match-001 --client player0 --participants 4 --output debug/re/test-match-001/player0

显式附加会修改运行中代码且可能改变时序，仅用于开发测试。原型只接受 SHA-256 为 0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba 的 EXE，并检查实际模块基址与所有配置中的 hook 窗口字节；已有改写会拒绝安装。没有自动开启启动器附加。

记录 main CRC 完成值、Scenario.Random 调用来源/输入槽/索引/返回值和失配事件，失配时冻结，Ctrl+C 停止并卸载。manifest.json 保存覆盖状态、模块文件哈希、起始帧与丢记录/错误计数；events.jsonl 持续落盘。默认上限 256 MiB，达到即停止并标为 size-limit。退出未排空标为不完整。不能主动调用目标 RNG/CRC 获取状态，否则会改变随机数序列。

收集各端目录后：

    conda run -n waw2 python tools/analyze_re_flight.py debug/re/test-match-001/player0 debug/re/test-match-001/player1 debug/re/test-match-001/player2 debug/re/test-match-001/player3 --output debug/re/test-match-001/analysis.json

启动器可调用 tools.analyze_re_flight.analyze([各端目录])；采集可在工作线程调用 tools.record_re_flight.record(pid, match_id, client_id, participants, output, stop_event)。UI 接入尚未完成。

execution-divergence-localized 表示捕获区间内的 RNG、对象贡献或事件执行分叉定位，insufficient-evidence 表示证据缺口；root_cause_confirmed 当前始终为 false。仍须追不同路径的输入、分支及写入者。跨局、缺玩家、丢日志、晚附加、模块哈希不符不能声称完整因果链；裸指针、OS 线程号不作同步状态相等条件。

## 静态纠错依据

tools/audit_sync_binary.py 从匹配 EXE 连续解码 1741 条指令，18 个观察点按字节与指令边界核验；docs/sync-binary-audit.json 是静态文件证据，docs/sync-debug-plan.json 是观察计划，不证明执行或根因。

- 0x64731C 是 CALL 0x64DAB0，真正 CRC 环形表写入在 0x647334。
- 0x64DE3F 调用 0x65C780；0x64DE4A 是 MOV ECX,EDX。0x64DE54 写回 ROL32(old,1)+random_return（模 2^32）；0x64DE70 调用 0x650A90。
- 本地 Ares/YRpp/Randomizer.h 将 0x65C780 定义为 Random()；ScenarioClass.h 的指针 0xA8B230、Random 偏移 0x218，与当前参数和 XOR 环形实现吻合。这支持 Scenario.Random 命名，不证明历史事故由它造成。
- 0x650A90 在 0x650AB7 或 0x650AF2 再调用 RNG，不是无副作用的报告函数。连续解码范围未见对 0xAC51FC 的直接写回，只见读取；旧说法“按玩家重置主累加器”无此证据支持。间接调用完整副作用尚未审计。
- MOV 之前内存仍为旧值，新值在 EAX/ECX；循环内观察点不是循环结束，也不是独立 section CRC。
- 0x64C6F0 的记录地址为 0x8B4204+3*EAX；本地 CRC 源帧为 event_frame-delay，然后取低 8 位。不能以报告帧/事件帧直接代替。
- 旧 compare_sync_debug_logs.py 比较全部字段且按地址排序，仅能浏览原始差异。新分析器用日志序列截止于 CRC 分叉前，不能用之后的 RNG 解释此前 CRC。
- 历史 ZIP 实为 31 个事件、93 份文本。旧 94 份误含 SYNC355.0.jpg 并污染频率，已重建索引。30 个同帧同版本事件，SYNC365 混合；不能按跨局帧号关联。

## 验证与未完成事项

10 个离线回归用例通过：正常线程差异、调用路径分叉、丢记录、跨局、晚附加、模块版本差异、仅 CRC 差异、事后 RNG 排除、缺参与者和截断日志。tools/test_re_probe_runtime.py 编译运行独立 x86 合成程序，实际 Frida hooks 记录两次 RNG、一次 CRC、一次 mismatch，返回值和索引推进符合预期，零报告丢弃/错误且成功冻结。没有启动或附加游戏；合成测试不证明游戏兼容、性能、完整浮点透明性或线程安全。

命令行 --help 和启动器包导入已验证。采集结束会保全大小限制内的 SYNC、spawn.ini、spawnmap.ini 与 DEBUG.txt，记录哈希/修改时间/读取稳定性；这些文件可能来自之前的对局，不能自动当作本局证据。

未完成：真实 359 多人联机验证、命令收发/执行链、对象 CRC 输入与逻辑身份、字段首次写入、RNG 初始全状态与重播、保存/读档纪元、分支输入与调用链、C++ 层、启动器按钮和多端自动汇总。应逐步补齐这些信息，用单变量复现实验确认根因；不能把压制弹窗当修复。

当前是可执行开发原型，不能宣称任意 RE 一键准确判因。

## 房主诊断包汇总（2026-10-31）

`tools/re_case_bundle.py` 现在提供 `analyze_bundles(zip_paths, output_dir)`，可由启动器/房主流程调用。每位玩家可用 `build_bundle([capture_dir], player.zip)` 导出自己的 `manifest.json`、`events.jsonl` 和附属证据；房主在“RE 诊断”窗口选择同一对局的多个 ZIP 后汇总。也支持先将多位玩家目录打成一个包，再作为单个 ZIP 导入。

导入时检查 ZIP 路径、条目与总解压大小、客户端 ID、对局 ID、必须文件及源文件 SHA-256。全部证据先解到临时目录，校验和分析成功后才发布报告；报告附 `bundles.json` 记录各上传包 SHA-256 和收到人数。缺少玩家的情况仍应按证据覆盖不足解读，不能把不完整记录当完整联机事故。

定向验证：`conda run -n waw2 python -m pytest tests/test_re_case_bundle.py tests/test_re_diagnose.py -q`。截至此记录，12 项通过；ZIP 导入/篡改测试使用合成记录，因为工作区没有可供 roundtrip 的真实采集目录。此功能只打通离线包汇总，不会补回事故发生前未采集的执行历史；最新 RE 根因仍未确认，生产自动采集和网络传包也未完成。
