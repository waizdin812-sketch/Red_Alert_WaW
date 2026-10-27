# RE 诊断任务续作记录

## 当前目标

为多人联机 `gamemd.exe` RE/SYNC 事件建立可重复的证据采集、跨客户端比对和动态逆向流程。根目录 `SYNC0.TXT` 到 `SYNC3.TXT` 只是参考样本，不能据此宣称已找到通用根因。

## 已完成

- 已用 Ghidra 分析根目录 `gamemd.exe`，SHA-256 为 `0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`，镜像基址 `0x00400000`。
- 已确认 SYNC 写出相关静态位置：`0x0064DEA0`、`0x006516F0`；格式串指令起点为 `0x0064DEC4`、`0x00651716`。`0x0064DEC5` 位于立即数内部，不应作为断点。
- 已更正此前对候选地址的误判：Capstone 直接解码显示 `0x00698A2D` 是 `TEST AL,2`，处在配置/调试选项读取路径；`0x00698C35` 是 `JNE 0x00698C40`，不是比较指令。`0x00698C24` 和 `0x00698C37` 才是 CMP，但属于 PrintCRC 配置读取比较，不是已确认的游戏同步状态比较。`0x00698A41/0x00698C5A` 亦从默认断点计划移除。当前只把 `0x0064CCF2` 当作 Out-of-Sync 通知结果观察点。
- 已确认 359 的真实失配触发：`FUN_0064C380` 在 `0x0064C6F0` 执行 `CMP EDX,ESI`，比较本地帧 CRC 环形表与 type `0x1C` 帧同步事件的 CRC；`0x0064C6F2` 的 JNZ 进入报告路径。`FUN_0064DAB0` 生成本地状态 CRC，`0x0064731C` 按帧号低 8 位保存环形表。
- 已建立文档：`gamemd_sync_reverse_evidence.md`、`gamemd-sync-ghidra-evidence.txt`、`x32dbg_sync_logging.md`、`multiplayer_desync_analysis.md`。
- `tools/analyze_sync.py` 已按索引和重复出现次数对齐 CRC 行，避免插入行造成简单行号错位。
- `tools/collect_re_case.py` 已支持 `--label`、`--sync-dir`、重复 `--include`，并生成哈希 manifest。
- `tools/diagnose_re_cases.py` 已改为递归发现 SYNC 文件、按相对路径区分客户端，并按身份对齐报告行；输出中的“单客户端优先线索”不代表因果证明。
- `tools/watch_sync_case.py` 提供独立轮询式 SYNC 证据保全，不注入游戏；复制报告并记录 SHA-256、可见游戏/Syringe 进程快照，改写时保留多个版本。

## 当前已知问题

已修复旧 manifest 读取兼容性（支持字典、列表和字符串项过滤）；聚合器按事件根目录下客户端子目录递归读 SYNC，忽略根部报告；采集器新增 `--sync` 明确拷贝报告，并避免在清单中列出清单自身。

注意：采集器输出必须是尚不存在的新目录。远程玩家若不在此仓库中运行，需将 `tools/collect_re_case.py` 随工具包提供，或直接保全各客户端原始文件和 SHA-256 清单；仓库中的路径仅为本地示例。

聚合器现已增加多事件 `summary`，统计重复差异区段和确认的 artifact hash mismatch；manifest 哈希按客户端归并，区分缺文件、多版本歧义和真实跨客户端不一致。字段名为 `section_difference_clues`（每区段排序后的首个身份差异，不是时间上的最早差异）。真实四 SYNC 样本再次聚合出九个差异区段和六类一致哈希；另以缺文件/同客户端多哈希夹具验证不会误标为跨客户端版本不一致。脚本从仓库外工作目录执行 `--help` 也能正常启动。

真实四 SYNC 样本经 `collect_re_case.py` 组成四客户端临时证据包后，整条采集/聚合验证抓到并修复了身份集合错误：聚合器原来把身份映射的 values 当作身份键，导致差异列表为空。修复后检测到 Aircraft、Anim、Building、BuildingType、Bullet、Factory、Infantry、Infantry Type、Unit 等差异；例：Aircraft index 00000 离群在 SYNC0，Anim index 00443 离群在 SYNC2，Building index 00031 离群在 SYNC3。双事件输入可在 summary 中统计九个重复区段。它仍然只是最终状态差异，不能证明因果。

观察器已通过临时目录测试：捕获 SYNC、写哈希清单、第二次改写会生成另一个序号快照；watcher 和其他工具均通过 `py_compile` 与 `git diff --check`。

## 下一步

1. 用合成报告验证插入行不会改变已有索引 CRC 的身份对齐（已验证；最早报出的缺失身份是确实不同的 `00002 cc`）。
2. 以 `docs` 样本路径跑聚合器、py_compile 和 diff 检查（已通过）；因为根目录 SYNC 没有独立客户端目录，不把它直接当聚合器输入。
3. 将 `watch_sync_case.py` 观察器用于下一次可复现/真实 RE，形成实际客户端包；随后与每客户端文件哈希及 x32dbg JSONL 合并分析。
4. 为真实事件约定目录布局，例如：
   `case-YYYYMMDD/client0/`、`client1/`……每个目录各自运行 `collect_re_case.py`。
5. 继续从候选地址采集 x32dbg JSONL：帧号、地址、寄存器、相关内存、返回地址和调用栈；四个客户端分别保存，再运行 `compare_sync_debug_logs.py`。
6. 只有在相同文件/配置、可重复最早状态差异、可定位上游写入者，并通过单变量复现实验证实后，才把候选项称为根因。当前缺少这样的实时多客户端调试日志，因此样例根因仍未证实。

## 暂停交接（2026-10-27）

恢复工作已完成从 `0x0064CCF2` 通知点向上追踪，定位到实际比较 `0x0064C6F0`。它比较 `EDX=[0x00B04474+(((event_frame-event_slot)&0xff)*4)]` 与 `ESI=[event_record+0x07]`；记录基址 `0x008B4204+event_index*0x6F`，event frame/slot/type/ID 分别在 +3/+0x0D/+0/+2。定点导出脚本 `tools/TraceSyncPath.java` 和 Ghidra 工程 `D:\Application\REA-Infantry\projects\gamemd_re.gpr` 可供复查。

动态采集可在已确认的比较链设置断点，但尚无四端运行时日志，故“触发条件”已证实、“为何各端 CRC 输入分歧”仍待根因定位。优先对齐四端 EDX/ESI、帧/slot/type/ID 和 `FUN_0064DAB0` 输入类别。

用户说明历史 ZIP 发生于 359 之前；它是用于找共性模式的历史故障语料，不应因年代早而排除。排除版本/帧混杂的 SYNC365 后，其余 30 个同帧同版本事件里 Building、BuildingType、Factory、Infantry Type、Unit 区段均在事件聚合层面出现跨客户端差异；逐报告重新计算的频率为 Infantry 24/30、Anim 22/30、Aircraft 21/30。此为末态区段差异频率，不表示因果，也不能直接证明 359 已解决或仍存在；必须结合真实触发日志和当前版本重复实验验证。原 ZIP 未改动。

## 续作增量（2026-10-27）

- 重新核对归档：外层有 31 个事件 ZIP、94 份 SYNC 报告；SYNC365 的帧和版本字段都不一致，剩余 30 个事件同帧同版本。旧记录总体仍是版本 299/328/330 等运行记录，不能直接当作 359 的复现结果。
- 新增 `tools/build_legacy_sync_index.py`：可从原始 ZIP 重建逐事件/逐报告索引，包含报告哈希、帧、版本、不同 section，并附上与 359 首个 Framesync CRC 失配帧的连接规则。保留旧摘要及原始压缩包，不覆盖来源。
- 对 FUN_0064DAB0 的反编译复核确认：主 CRC 由多轮实体集合滚动累加，然后调用 FUN_00650A90。后者用于生成按玩家及 House/Infantry/Building/Aircraft 分类的诊断报告 CRC；报告循环会重置 `[0x00AC51FC]`，所以这不是可直接当作主帧 CRC 分段值的边界，也不能把 SYNC section 等同于主 CRC 的组成部分。
- `FUN_0065C780` 从 `param_1` 指向的状态读取两个环形索引和 250 个 DWORD 状态槽，对当前槽执行 XOR，再推进索引，越界时清零索引。静态反编译说明它是一个 XOR 环形状态/推进器，尚未证明其用途就是标准 RNG，也未证明其返回值的状态归属；不能据函数名或 SYNC 的 Random Number 标签过度推断。
- 当前 Ghidra 导出没有保留 `FUN_0064DAB0` 内指令级地址映射，故 `tools/make_sync_debug_plan.py` 暂把主 CRC 各集合的断点标为待核验边界，不伪造准确地址。后续需补一个 Ghidra 脚本导出该函数的指令与基本块地址，再更新采集计划。
- 续作时扩展并运行 `tools/TraceSyncPath.java`，从现有 `gamemd_re` Ghidra 工程导出真实 VA/bytes/长度/反汇编，保存在 `docs/gamemd_sync_crc_disassembly.txt`。已确认主累加器写回点 `0x0064DB4A/0x0064DC0E/0x0064DCA6/0x0064DCDD/0x0064DD73/0x0064DE1F`，分别穿过几个实体集合及 map/logic layer 循环；这些点的 `[0x00AC51FC]` 都是滚动总和，不是独立 section CRC。debug plan 已改用这些真实检查点。
- 指令证据进一步显示 `0x0064DE3F` 调用 `FUN_0065C780`，参数为 `[0x00A8B230]+0x218`，其返回在之后并入主 CRC。该被调函数是通用 XOR 环形状态推进器，业务语义还待追初始化/写入者；不能未经证明称为 RNG。`FUN_00650A90` 则为报告生成路径的独立按玩家/类别摘要函数。
- 项目 Python 工具使用 `conda run -n waw2`。PowerShell profile 的执行策略警告与本次任务无关；UTF-8 文件应通过 Python 明确指定编码读写。

跨版本分析规则：历史报告用于提名要检查的状态类别；当前 359 动态采集先以 `0x0064C6F0` 找实际 CRC 首发失配帧，并记录 event frame/slot/type/ID 与本地/event CRC；再按同一局内帧回看日志和该帧 SYNC。历史报告的 `Frames` 通常是报告生成时的末态帧，不保证等于首个失配帧，因此不能按历史帧号与新事件做直接匹配。只有复现中将实时 CRC 差异定位到具体对象/字段的首次写入，并通过单变量实验改变或消除失配，才能称为根因；没有复现只能列线索。对于旧样本，不能仅凭某 section 常见或在 359 报告中相同/不同，宣称已修复/未修复。

## 暂停交接（2026-10-27，补充静态核验）

本轮按 `docs/gamemd_sync_crc_disassembly.txt` 逐条核实了 359（目标哈希仍为 `0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`）的 CRC 指令窗口：

- `0x0064DB4A`、`0x0064DC0E`、`0x0064DCA6`、`0x0064DCDD`、`0x0064DD73`、`0x0064DE1F` 的确是把当前滚动累加器写回 `[0x00AC51FC]` 的指令。它们可作同帧累计值采样点，但不能解释为独立对象区段 CRC；地址语义依赖此哈希的 359 EXE。
- `0x0064DE3F` 是 `CALL FUN_0065C780`，现有导出下一条是 `0x0064DE44: MOV EDX,[0x00AC51FC]`。导出随后跳至另一个函数，故没有覆盖 `0x0064DE4A` 之后的代码；不能从现有文件核实返回值在哪里加入或写回，也不能把 `0x0064DE4A` 用作已验证断点。下轮先修正定点导出，让 `FUN_0064DAB0` 连续覆盖完整函数，另查 `FUN_00650A90` 的真实调用地址。
- 核验发现 `docs/sync-debug-plan.json` 与生成器 `tools/make_sync_debug_plan.py` 状态不一致：JSON 含旧候选 `0x0069873D` 和 `0x0064DE4A`，生成器则存在重复 `crc_checkpoint_sites` 键，后一个旧列表会覆盖前一个新列表；并且 `0x0064DE3F` 被重复赋予“主 CRC 调用”和“报告摘要”两种角色。恢复时先修生成器与 JSON 结构，去掉未经验证地址，分别标出主 CRC 环形状态调用和报告分类摘要真实调用点，再重生成并校验计划。
- `docs/gamemd_sync_reverse_evidence.md` 和 `docs/x32dbg_sync_logging.md` 仍有“FUN_0064DE3F 后进入报告分类摘要”的描述，但该调用点的机器码窗口尚不完整。此前材料指出 `FUN_00650A90` 是报告侧分类摘要；本轮没有完成它在 `FUN_0064DAB0` 中的准确调用地址核验，恢复时先用完整连续指令确认后再改文档。
- 历史 ZIP 统计口径须统一为新索引：31 个事件 ZIP、94 份 SYNC 报告；30 个同帧同版本事件，`SYNC365` 混合故保留但不纳入共性频率。若旧文档仍写 93 份，注明旧筛选口径少计一份，或统一更正为 94。

根因仍未确认：尚无 359 多客户端同帧 x32dbg/WinDbg JSONL、同一局动态复现或字段写入者追踪。本轮没有运行时实验。下一次恢复优先：修正 debug-plan 生成器的数据结构与地址；准确标出主 CRC 返回值合并和 `FUN_00650A90` 调用；继续追 `0x00A8B230+0x218` 状态结构的初始化、写入者、其他调用者及 type `0x1C` CRC 事件的创建/发送链；随后按四端相同断点采集，并使用历史差异只排优先级，最终以字段写入回溯和单变量重复实验证明根因。

最终程序应是“轻量后台证据采集器 + 离线分析器”两层结构。后台部分只监控 `gamemd.exe`、RE/SYNC 生成并保全文件；离线部分负责跨客户端比对和动态日志分析，不能仅凭一次 SYNC 自动断言根因。
