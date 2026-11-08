## 2026-11-08：最新承接入口

先读 [生产指令写入与停止录制修正](re_production_writes_20261108.md)。133 对真实写入和工厂地址复用已核验；新增低 8 位语义比较修正、部分安装失败保留 owner、普通/种子失步冻结实验。最新生产 ZIP 重导入验证 2,410 个共同帧一致。自然 RE 根因未确诊，goal active；下面为此前记录。

后续已完成 [真实双进程生产链验证](re_production_live_validation_20261108.md)，先读此文。展开/生产/暂停/恢复/取消/再次生产及完成待放置均有双方实录；CRC 0–2405 全同。报告与两份 ZIP 在 debug/re-production-live-20261108/。没有自然 RE 根因结论；goal 继续 active。下面段落保留此前状态。

先读 [本轮续作记录](re_production_continuation_20261108.md)。用户 `2ab54f2` 的工厂生产采集、滚动记录和 UI 改动已作为基线保留；新增生产命令—调用—前后字段解释模块与报告。扩大回归384通过，最后来源标记修改后的定向24通过。已生成新版目录式启动器及四人合成分析示例（明确非游戏实录）；未确诊自然 RE。实际 EXE 按钮验收被桌面工具连接故障阻塞，打包内容/资源一致性和进程存活检查已完成。后续优先真实双端生产/取消场景、具体字段写入者和生命周期身份；不要从旧段落误判为已完成通用根因分析。

## 2026-10-31: Native two-client transport assignment observed

New --combat --transport fixture: one REProbe0 HTNK and SAPC, original rules unchanged (HTNK size4; SAPC passengers16/sizelimit8). Only sender queues native mission7, both target AND destination carrier. Initial d71645b749ec used null destination: command executed but no assignment, correctly FAILED. Corrected a8a1f4e495b7 succeeds: both command frame72, assignment frame128 at73A768, confirmed next instruction; IDs1098429->1098430, old0. Actual UpdatePosition caller4B2215, arg2, event_seq=null (delayed action), so do NOT label nearest earlier network event as proven direct parent.1940 shared CRC frames0..1939 equal; zero capture errors, clean native exception checks, owned process cleanup/input restoration passed.

Evidence docs/re-network-transport-destination-20261031.json plus re-transport-assignment-validation-20261031.json; original failed run retained. tools/validate_re_transport_fixture.py requires separate transport identity, same match, archived source hashes, full row continuity, actual Enter delivery, unique mapped units, confirmed association and CRC after it, runtime cleanup. Existing lethal-airport validator unchanged. JS queue behavior tests extended;24 targeted harness/controller/origin tests passed before final stricter report gates; real capture revalidation passes these gates. Full gameplay root cause unproven. Next: delayed command-to-field provenance and legal unload/destruction to observe nonnull association clearing, plus production recorder/host integration. Goal active.

## 2026-10-31: True native method entry and extension bridge resolved

Unit vtable7F5C70+18C->739EC0, bounded direct machine-code walk1401 instructions reaches73A768 through73A6F1 JMP C2B0D3 -> CALL C2D84E -> JMP73A6F8. Ghidra incorrectly labels JMP as UNCONDITIONAL_CALL and decompiles function calls; use raw instruction control flow. C2D84E copies source+8C to destination+8C before association store. Evidence docs/re-association-unit-method-walk-20261031.json and re-association-bridge-audit-20261031.json. Native method entry now hooked for actual caller/argument and receiver context, embedded only when assignment occurs; 15 SHA/byte gates pass, JS actual-callback fixture and105 targeted tests pass. No new native run; entry hook performance/real assignment hit unverified.

Local YRpp labels slot18C UpdatePosition, slot184 GetCurrentMission; raw path requires argument2, returned mission7, nonnull distinct candidate, same cell coords,65AD50 success, candidate type+5E0>0, virtual278 command15 return1. Thus this is Unit entering transport candidate, NOT aircraft radio docking; keep both validation tracks separate. Needs legal native network Enter experiment and method runtime verification. Goal active, no true RE root cause/fix.

## 2026-10-31: Nonzero association assignment source instrumented

Static SHA-gated Ghidra MOV-destination inventory finds80 exact+11C candidates; initial97 included11C0/etc and is superseded by exact export. Offset collision is real:7217A0 copies frameclock;4521ED writes nested object field, not established Transporter.73A768 writesESI->[EBP+11C], confirmation73A76E; captured source pointer/ID/vtable added, without dereferencing old target. C4B2F4 is another nonzero writer candidate in extension path with710470/4733A0, not instrumented yet.6F2B93 initializes zero.

TraceAirfieldDamage now emits instruction count required by independent exporter. New counted export verifies608 instructions against EXE, zero mismatches; bounded73A6F8 walk49 instructions. DB function73A6F8 starts mid-context (unaff registers), NOT proven true entry. No new game launched: previous empty-association fixture would not validate nonzero writer. JS memory fixture confirms actual callbacks, no old-target dereference, orphan error and changed-ID visibility. General report assignment_origins links prior confirmed73A768 writes to branch consumers and invalidates across observed ID assignment/destruction/other writes, with loss and cutoff guards. Details appended docs/re_association_evidence.md. Goal active, real writer hit and legal nonnull association scenario still pending.

## 2026-10-31: Association +11C conditional writer captured

Added SHA/byte-gated7078B2 check,7078D5 actual store,7078DB confirmation to mission probe, filtered to watched network target+candidate ID. Generic field-write pairs plus association-before/after preserve short-circuit operands and explicit notification context; independent model/general JSON/Chinese HTML and integrity checks integrated. tools/verify_re_association_branch.py executed original bytes in Unicorn:162 synthetic cases pass (not real gameplay).99 targeted tests pass.

Real isolated capture5eaf00f6457b:2146 shared frames0..2145 CRCequal, complete fixture validated, zero dropped/errors, cleanup/restoration passed.50 branch pairs/client (40 frame736,10 frame737), ALL old+11C=0 and nonnull expired pointer, so native comparison skips; ZERO stores. This validates observed skip path and hook integration, NOT real clearing or docking. Earlier5829537dccfa ended frame701 before lethal event and FAILED fixture; retained, not relabeled. See docs/re_association_evidence.md and re-association-capture-validation-20261031.json. No real RE cause/fix. Goal active. Next needs legal nonnull association + assignment provenance and changed-behavior scenario; do not repeat this empty-association baseline. Production C++ recording and full host collection remain unfinished.

## 2026-10-31: Cross-incident corpus revalidated from original bytes

User explicitly wants latest docs/RE/new as broad causal-validation material, not single-case fixation. Added tools/re_sync_corpus.py and archive-byte parser; docs/RE/corpus-20261031-v2.json independently rereads 31 legacy incidents/93 TXT and 1 current incident/4 TXT without extracting or modifying inputs. Legacy index had Frames='endRate: 5' for SYNC353; actual original frame15970 recovered. Recalculated eligibility remains30 legacy incidents; SYNC365 excluded for differing frames AND versions. Historical self-reported builds299/328/330; filenames are not EXE versions. Latest four hashes match prior v2 triage; slots71..78 unchanged. Bullet Type's now explicitly present30/30 legacy eligible cases, differing0/30. Snapshot category/partition overlap is NOT root cause. Nine focused tests passed. See docs/RE/corpus-validation-20261031.md. Goal active; no new native run, no real RE root cause or fix confirmed.

Also inspected saved re-notify-callers-20261031.txt: 5F5280 and5F65F0 reach7258D0 after branch joins; earlier predicates are not notification execution gates. 5F65F0 passesDL1, then virtual+D4, clears+90, optionally appends to global vector. Database/static evidence only; don't label vector or return enum without verification. Next continue upstream trigger/field-write coverage and changed-behavior controls; production recorder/host collection remain unfinished.

## 2026-10-31: Damage ancestry from complete archived trace

No new game run. b022900da62c first four notifications at736 occur inside same Building.ReceiveDamage (entry health20, input90, return4); fifth at737 has no active recorded damage. Same-thread stack reconstruction, CRC cutoff and capture-loss guards now in general JSON/HTML. Evidence docs/re-invalidation-damage-origins-20261031.json. See re_invalidation_evidence.md. Input90 is NOT net damage; matching normal path is NOT an RE cause. Next caller function/predicates and changed-behavior controls, plus production capture/host integration. Goal active.

## 2026-10-31: Explicit invalidation parent context

Capture b022900da62c: five airport notifications/client (four frame736, one737); only first from RVA1F5316 encloses six target clears; no captured RNG inside. Other callers RVA1F661B/3BD6C. 951 equal CRC frames, clean complete experiment. General JSON/HTML validates and exposes explicit notification ancestry; 163 targeted tests passed. Scope only previously observed network target pointer+candidate ID, not complete lifetime coverage. See docs/re_invalidation_evidence.md. Next resolve caller predicates and upstream damage context, transporter writer, production capture. Goal active; no real RE root cause proven.

## 2026-10-31: Invalidation clears targets before airport deletion

See docs/re_invalidation_evidence.md. Capture c1caf28cc806: six null-target setter transitions/client at frame736, airport deleting wrapper at737; 796 equal CRC frames, complete clean experiment. Earlier e15ed46f3f9a FAILED: client1 dropped60393 startup rows. Isolated network fixture queue enlarged262144, production unchanged. 160 tests passed. Static transporter clear writer found7078D5, not runtime verified. Next parent invalidation context/predicate inputs/RNG and writer capture. Goal remains active; no real RE cause proven.

## 2026-10-31: Building destruction linked to actual ID origin

Capture d596818b36f3: both endpoints airport ID1098436 frame0 assignment -> frame737 deleting-wrapper completion, caller RVA325D7D, delete requested. 819 equal CRC frames, clean lifecycle. Only Building wrapper coverage; no allocator proof or universal destruction tracking. Command origins flag post-destruction references without new assignment. See docs/re_object_identity_evidence.md and re-building-destruction-validation-20261031.json. Next trace invalidation/target writers around actual destruction and expand lifecycle coverage. Goal active, no real RE root cause proven.

## 2026-10-31: Identity volume source and general report origins

Offline profile: 92650/92924 client0 ID assignments at frame0, 75558 from Cell constructor (81.3 24/24 calls each client linked, loader issues empty. No game launched this increment. Startup versus runtime performance must be measured separately. Next: real destruction coverage, transporter writers, low-overhead capture. Goal active.

## 2026-10-31: Actual object ID assignment observed

See docs/re_object_identity_evidence.md. Capture 565057a56463: 92924/92928 ID assignments; six commanded receivers/client linked to frame-0 actual assignments. 760 equal CRC frames, clean lifecycle. Repeated-address assignment is NOT destruction proof. All-object JS logging expensive; inspect existing caller/class distribution before more runs. Correct IRTTI Create_ID slot +0x14 -> 0x410230; initial +8 candidate was wrong, documented. Transporter +0x11C actual writers still pending. Goal active; no real RE root cause proven.

## 2026-10-31: Native timer predicate explains skipped target policy

See docs/re_target_policy_evidence.md follow-up. Airport vtable +0x160 resolves to 0x41BF40 timer predicate. Capture 5705cefa574c: six pairs/client, start=0 duration=0 clock=72 -> native AL=0 matches independent signed model; 1216 equal CRC frames, clean lifecycle. Owner relation receiver is original TARGET owner, not attacker. Without redirection same owner returns true, so timer activation alone cannot exercise clear branch. Next audit target+0x11C redirection/lifetime writers; preserve broad lifecycle/RE goal. No real RE root cause proven.

## 2026-10-31: Target policy probe, branch not reached

See docs/re_target_policy_evidence.md. New byte-verified owner-predicate/clear/exit hooks added to isolated fixture. Native capture b46b147c6b2a: 1241 equal CRC frames, clean lifecycle, 24 calls and six ordinary stores each; ZERO policy chains. Do not claim dynamic branch validation. Next inspect preceding virtual type/+0x160 checks and design legal branch-reaching scenario. General loader preserves/checks policy records. Goal active, real RE cause still unproven.

## 2026-10-31: Cross-client mission comparison

compare_missions now compares validated local calls under identical decoded command contexts, with module-hash and loss/thread/coverage gates. General JSON and Chinese HTML expose candidate divergence stages; lifetime uncertainty prevents overall verdict promotion. Archived capture 8206e2cafdac: 24 calls aligned, observed-stages-equal. 132 targeted tests passed. See docs/re_mission_general_evidence.md and docs/re-mission-comparison-validation-20261031.json. Next: object lifetime evidence and actual redirect/clear branch inputs. Goal active; no historical RE root cause proven.

## 2026-10-31: General mission evidence integration

See docs/re_mission_general_evidence.md and docs/re-mission-general-validation-20261031.json. General loader retains and validates call/store evidence. Archived capture 8206e2cafdac: each client has 24 calls / 6 confirmed stores, no link issues. Artificial-fixture rejection preserved; no real RE root cause proven. Cross-client mission alignment and lifetime tracking remain pending. Goal remains active.

# 最新恢复入口（2026-10-31，新 EXE359 四端记录）

本日最新：docs/re_target_store_evidence.md，capture-8206e2cafdac。双方六条Attack已捕获实际0xC2B2F6写[ESI+0x2B4]及0xC2B2FC确认、setter返回最终值；旧null→机场候选1098436。共同1261帧一致，严格--require-target-store通过，报告re-network-target-store-validated-20261031.json。另发现扩展重定向0xC2B2EE和清零0xC2B348（仅静态，未采）；不可把所有传入目标等同最终目标。destination写入、网络Enter和真实RE根因仍待验证。不要重复无新增问题的同一基线。

最新实测：capture-3425ec01cd10（re-network-mission-transitions-20261031.json），隔离network fixture新增四对任务虚调用前/后探针。双方六条Attack均捕获convert→queue→target→destination及返回，共同1261帧CRC一致、无原生异常。严格结果re-network-mission-transitions-validated-20261031.json；详情见re_network_mission_semantics.md后续段。queue实际从-1变1已观察，target/destination目前只有调用参数，尚无确切字段写入，Enter仍未实现。下一步可沿实际虚方法RVA进入目标/目的地setter追写入，并核实合法机场归属场景。不要重跑正常基线代替新增覆盖验证。goal保持active。

最新新增通用type4普通MegaMission语义解码：docs/re_network_mission_semantics.md。analyze_re_flight现在可定位source/mission/target/destination/follow的输入分叉；planning==1和type5保持未知。真实双端capture-1d0e188c5f84各六条攻击解码已独立对照，证据network-mission-decoder-validation-20261031.json。新Ghidra只读导出network-mission-producer-20261031.txt。实际普通任务入口0x4C71CA；0x4C718C是相邻路径，不得误用。网络停机/归属尚未实现，不能把普通事件解码通过宣称停机或根因成功。

本日后续优先读 docs/re_network_aircraft_observation.md。修正双端观察夹具重复入队、销毁后继续扫描和验证器漏读fixture-aircraft-observation；新增实际JS行为测试。最新capture-1d0e188c5f84通过严格实验验证：1274共同帧一致、第60帧双端均无radio互联，零原生异常、清理恢复通过。报告re-network-aircraft-once-20261031.json。未实现网络Enter/停机，不得把此前单端SetDestination/QueueMission当双端网络命令证据。下一步需合法可控对象归属及target/destination语义审计，不能控制Neutral飞机就宣称正常玩家操作。失败首版/v2/v3及v4审计均在新文档保留。goal仍active。

优先读 docs/RE/current359-20261031-analysis.md 和 current359-20261031-triage-v2.json；下方旧时间线中的进度/地址/计数冲突以新证据为准。用户强调新样本服务通用因果诊断，不应只钻一个事故。

新批 23374 报告帧、0/1 与 2/3 分组、CRC 槽71–78不同；23367只是假设环槽最新映射后的候选首差帧，实际 offending 比较源23368。末态移动/创建差异不能作为根因。首版 triage 的 layer 误归类已修，采用 v2；原始新报告未改。

在双端网络夹具中新增 --aircraft 变量并完成同机验证：一个 Neutral ORCA 被两端加载，但没有宣称已停机或已建立关联；0–770 共771帧CRC连续一致，专项验证通过。下一步是通过已审计的原生 SetDestination/QueueMission 建立双方可观测的停机关系，再做AOE/非AOE及致命/非致命对照。

修复 retained-hook lifecycle 的 finally return 吞异常、status recording 和缺少强持有等问题。双端隔离 experiment-c2c94b9a168a 已通过完整专项验证：0–850共851帧一致、无原生异常、进程清理和输入恢复通过。完整记录 docs/re-network-combat-owned-lifecycle-20261031.json。27项针对性测试通过；未证明真实RE根因。旧a42c39e3435f仍不算成功，不回填旧manifest。

继续：原生网络飞机关联 + AOE/非AOE 对照、对象生命周期与首次字段写入，继而C++采集/性能及房主收集。goal保持active。此次未改EXE/历史ZIP、未提交推送、未改其他并行逆向产物。

# RE 诊断任务续作记录

## 最新恢复入口：双端网络攻击与运行异常（2026-10-28）

先读docs/re_network_combat_runtime.md。无飞机Neutral机场双端实验capture-61dd246c7b1b：只有client0原生入队，两端六次命令执行及63次伤害序列一致，第736帧致命，共同0..1424帧CRC全一致，0丢失/探针错误。但两端Syringe在21:55:10记录0xC0000005 at0，整轮仍不通过；下一步查清异常阶段/栈，不能忽略退出或探针卸载可能性，也不能未经证据归因。配置已恢复、自有进程已清理。goal active。此前REProbe1归属实验在第0帧已分叉，原因为本端玩家预置建筑被加载器跳过，保留为失败实验。新增seed bypass观测修正正常分支误报，未改变游戏seed。

## 最新恢复入口：关联飞机死亡链实测（2026-10-28）

先读 `docs/re_airfield_aircraft_runtime.md`。capture-0847edce8fcd 已通过严格飞机链校验：第421帧双向radio关联且坐标稳定120帧后攻击；第1211帧机场致命伤68070 → base返回4 → 关联飞机伤害68156（caller +0x425F4、1500伤害）→ 飞机返回4及两次随机调用。0 dropped/errors，560271条；探针源码与配置归档哈希吻合，输入恢复、进程清理通过。不是多人RE复现或根因。

验证器及harness新增飞机专用门槛，101项定向测试通过。只读分支实测 `re-airfield-combat-orca-branches` / capture-d3f37fc9f452 已完成：634460条，0 dropped/errors，链校验通过，配置恢复与进程清理通过。第1211帧related_pointer=0，关联飞机非空，distance=128；实际进入关联伤害出口，飞机base返回4/血量0，实际进入死亡扩展。详情及序号见飞机实测文档，严格报告保留实际分支和归档哈希。下一步需要真实网络事件驱动双端对照及AOE/非AOE变量；尚无RE根因。老恢复入口仍保留作为历史，不能用其中“尚无关联飞机实测”覆盖本段。界面控制工具的本地pipe仍不可用；命令行和采集可用。goal保持active。

## 最新恢复入口：真实机场受击和空关联槽基线（2026-10-28）

本轮 progress，goal 保持active，未确认RE根因。优先阅读 `docs/re_airfield_combat_runtime.md`，其中保留失败场景及纠正说明。已定位预置对象归属查找失败（返回-1），按运行时名字修正后确认六辆HTNK与GAAIRC均创建/落地。Area Guard/Hunt未自动攻击机场，原因未知；界面操作服务native pipe不可用。

用单人隔离、明确标记的原生测试指令得到两次真实受击：第60帧指定目标并排攻击任务，第68帧开始，74次机场伤害均对应测试攻击者和DamageArea父调用，2500血量下降至最后一次受击前28，返回4并观察到血量0的删除入口。第二次74次radio容量均4、296候选全部空，建立无飞机基线。证据 `re-airfield-combat-commanded[-validation].json`、`re-airfield-combat-radio-baseline[-validation].json`；原始capture分别73c5ccd9791f和092e7ef99aa2，均在既有gated3隔离目录。0 dropped/errors、issues=[]，恢复原配置并清理自有进程。

新增可审计命令脚本、地图加载/生命周期观察、三个建筑分支观察与链验证器；人工干预记录不可进入普通多人根因结论，manifest/事件任一标记都会拒绝。90项定向pytest、JS语法、diff检查通过。未来记录新增probe源码/配置及SHA归档，先前实验未追溯回填。源码游戏EXE/配置未改，无提交推送，无新多GB副本。下一步先验证真正飞机停泊radio关系，再追关联销毁出口和飞机死亡扩展，之后做真实同步事件驱动双端对照。生产C++、房主收集、完整启动器按钮和真实RE修复闭环仍未完成。

第三次归档复测 `re-airfield-combat-archived-baseline.json` / capture-1f0026e4eec6，同样74次伤害、0 dropped/errors、issues=[]，511533条、4空槽、原配置恢复、自有进程清理。源码归档首次SHA检查失败：Windows write_text换行转换；配置SHA匹配。原始证据保留不篡改，已改write_bytes，14项聚焦测试再次通过且controller断言落盘源码/配置SHA。此修正尚未再次真实游戏运行；无需为相同伤害基线无休止复测，下一次飞机实验同时验证字节归档。

## 最新恢复入口：范围伤害父调用与真实启动验证（2026-10-28）

本轮为 progress：新增范围伤害机器码审计、采集/离线关联、原生 fixture 与真实游戏启动验证。goal 保持 active；没有确认机场 RE 根因或完成产品集成。详细证据见 `docs/re_area_damage_investigation.md`，优先于下面 v11 的旧说明。

1. 359 的 DamageArea `0x489280` 被扩展 JMP 拆出旧 Ghidra 函数边界；只读导出45条字节吻合，独立机器码直接分支跟踪1456条指令，调用体不展开。目标列表循环在 `0x489AB6 CALL [EDX+0x16C]` 分发七参数伤害，返回地址0x489ABC；建筑连带伤害返回0x4425F4，可区别调用来源。未证明真实 RE 执行或跨端差异。
2. 空中候选入口由 0xC2BD22/0xC2EF5D 的弹头原始字段+128/+129/+1E4及高度决定。288组原始字节 Unicorn 对照通过，包括阈值和有符号压力边界。只证明分支语义，不给字段强行赋业务名，也不认定停机必经该分支。
3. `--damage` 升为 `359-rng-crc-events-v12-area-damage`：新增 area-enter/leave 和 parent_area_seq，伤害/RNG 带 area_seq；范围调用也带当时 damage_seq，支持伤害内部再次触发范围调用。离线校验父链、返回、线程、缺失/过期上下文；报告附范围祖先，不把序号当跨端攻击 ID。
4. `docs/re-probe-runtime-area-verified.json`：41条、4对伤害、1对范围调用、0 dropped/errors，真实自有 x86 fastcall fixture；138项针对性 pytest通过。范围递归仅离线合成测试，非原生递归测试。旧 runtime damage 文件仍对应旧 JS，不能替代新版本证据。
5. 真实运行首次失败：旧 gated3 副本 Gate DLL 仅旧 Ready/Release，无 Accepted/Expired，缺确认且0条记录；终止确认身份的自有游戏后所有进程已回收。保留 `docs/re-probe-game-area-v12.json`。`test_re_probe_game.py` 新增 `--reuse --damage`，唯一采集目录、隔离/无远程配置校验、旧Gate备份再重建和 seconds+15 秒自有进程watchdog。
6. 重建后复测 `docs/re-probe-game-area-v12-current-gate.json`：复用 `D:/wenjian/moxing/qt5/waw-re-validation-20261027-gated3`，采集 `capture-ae1c4d099c87`，第0..153帧、44606条、0 dropped/errors，native release_acknowledged=true；无Syringe异常、全部自有进程退出。`docs/re-probe-game-area-v12-trace-validation.json`离线校验issues=[]。单人无操作没有CRC、没有area/damage调用，只能证明新hook安装/启动兼容性和已覆盖日志路径，不是伤害实战验证。
7. 修正前轮声明：RE_Capture.cmd 上轮未转发 --damage，本轮才支持第6可选参数。源码/配置原件未修改，未提交推送；测试副本仅重建诊断Gate并保留旧DLL，未新增多GB副本。

下一步：需要真实产生区域/建筑/飞机伤害，验证新记录与实际调用相符，再采候选遍历、关系/距离比较的实际出口及生命周期。使用既有隔离资源，设计同种子双端有/无飞机、AOE/非AOE、致命/非致命控制；不要将seed+1、人造日志或仅启动成功作为真实RE解释。仍缺多物理机器闭环、生产低开销采集与房主完整收集/启动器按钮。

## 最新续作入口：嵌套伤害采集与 AOE 线索（2026-10-28）

用户曾要求暂停，随后明确说“任务可以继续了啊”；当前恢复，goal 保持 active，未完成。新增玩家线索：攻击停有飞机的机场时，攻击者据说通常使用 AOE/溅射武器，但用户强调说法不准确。作为待验证假设，不能当必要条件、充分条件或根因；保留非 AOE 对照，不回到用 seed 不同解释日常 RE 的路线。

本轮已实现可选 Building/Aircraft ReceiveDamage 入口/返回记录，按线程记录 parent_damage_seq，入口保存对象指针/候选 ID/虚表/血量及七个伤害参数；返回只取返回值，不再解引用可能已销毁的对象。普通及范围 RNG 关联当前 damage_seq。静态文件 SHA 和运行中入口字节预检均保留；运行时已被其它模块改写则拒绝挂钩，不绕过检查。默认不开启伤害采集，新配置使用 `359-rng-crc-events-v11-damage`，原模式仍为 v10。

接口：`tools/record_re_flight.py --damage`，或 `record(..., damage=True)`；轮询 worker 和 `RE_Capture.cmd` 可传 `--damage`，`run(..., damage=True)` 可供启动器调用，但轮询启动仍不能保证采到初始化。尚未把该选项接入启动器主游戏启动生命周期/按钮，也未验证真实游戏中的新 hook。分析 JSON 和 HTML 新增伤害调用链，RNG 分叉附本端父调用链；不把本地地址、线程号或候选 ID 直接作为跨端身份，root_cause_confirmed 仍为 false。

证据：`docs/re-probe-runtime-damage-verified.json`，自有原生 x86 测试程序，39 条记录、4 对伤害调用，覆盖嵌套范围 RNG 与另一条普通 RNG，0 dropped/0 errors；原始数据通过同一 load_case 离线加载校验。关闭采集对照 `docs/re-probe-runtime-damage-disabled.json` 为 31 条、0 dropped/errors。126 项针对性 pytest 通过（damage/flight/event/field/controller/capture/RNG/diagnose/startup）。未启动 gamemd，没有真实 AOE RE 复现或修复证据。新 JS 的 SHA 以两份 runtime JSON 为准，旧 seed 验证文件仍对应旧 JS，不能冒充当前版本测试。

下一步：沿 EXE359 实际调用者定位爆炸/溅射目标遍历入口，证明其与已确认的建筑关联对象伤害路径如何相接；再采实际分支出口和关联对象列表，补齐同次攻击身份。需要区分“溅射直接伤飞机”和“建筑死亡连带伤飞机”的顺序/重复到达/对象有效性，但这些目前都是待查假设。不要仅凭嵌套、重复伤害或 RNG 数量不同判定缺陷。之后在隔离副本做同种子、同配置的 AOE/非 AOE 与有/无停机等对照，保留触发和不触发样本；最终要多物理机器实际玩家证据及修复反转验证。现有 pair 脚本仍会复制完整资源，不要无必要新增多 GB 副本。

主要修改：`tools/re_flight_probe.js`、`tools/record_re_flight.py`、`tools/audit_sync_binary.py`、新 `tools/re_damage_evidence.py`、`tools/analyze_re_flight.py`、`tools/re_event_payload.py`、`tools/re_diagnose.py`、`tools/re_capture_worker.py`、`tools/test_re_probe_runtime.py` 及相关测试。保留原脏工作区，不提交/推送，不改原游戏 EXE/配置，不删历史 ZIP。

## 行为空指部调查新证据（2026-10-28，恢复入口）

本轮 progress：新增 `tools/TraceAirfieldDamage.java`、`tools/audit_airfield_damage.py`、`tools/verify_airfield_branch.py` 和三个证据文件，调查详情见 `docs/re_airfield_damage_investigation.md`。REA MCP 没有 Ghidra 配置，复用现有本地 gamemd_re 工程只读导出，无重新全量分析或配置变更。

当前 EXE 字节确认建筑死亡保存关联对象列表后，在 `0x442586` 跳到 `0xC33D90` 扩展，按 `[building+0x118]` 关系、距离输入 `<256`、类型字节 `+0x16CB` 选择跳过/离开/伤害关联对象；其虚表伤害调用可进入飞机 `0x4165C0`，结果4又经 `0x41660C` 跳到 `0xC2E82F` 概率/对象创建扩展。这是静态候选链，不是 RE 根因；种子一致仍需记录前序状态、分支和随机数消耗。

验证：1731 条 Ghidra 导出指令与 EXE 原字节匹配；直接分支遍历飞机168、建筑668条，建筑另一个间接跳转 0x4427D7 尚未展开；20组原始机器码 Unicorn 分支试验通过（三类出口，栈平衡）。所有证据 SHA 绑定359；没有启动游戏、安装采样点、修改原 EXE/配置或提交推送。下一步把12个已列出的采样候选扩成嵌套伤害上下文，先合成验证后隔离同种子双端复现。goal保持active，真实根因闭环尚未完成。

## 恢复核验与证据纠错（2026-10-28）

用户恢复 goal 为 active。前一轮按用户要求暂停，属于已完成状态变更；本轮已修改采集代码并生成新的原生运行证据，属于 progress。尚未完成总目标，不得标记 complete。

- **纠正旧测试结论**：`re-probe-runtime-test-seed-hook.json` 与 `re-probe-runtime-test-seed-hook-2.json` 对应旧 fixture 未配置 `seedWrites`，27 条事件不能证明 seed 写入探针被执行。文件保留作历史证据，不再将其称为 seed-write 运行验证。
- 新 fixture 执行两次真实 x86 `MOV [absolute], EAX`（9→7→1），审计其 A3 指令编码，启用 before/after 两个相邻 hook，验证实际值、先后 seq 和线程关联。新证据 `docs/re-probe-runtime-seed-write-verified.json`：31 条事件、2 对 seed 写入、0 dropped/errors，初始化与复制到首次使用链仍通过。仅为合成 x86 程序，**不是当前 gamemd 的真实复测，更不是日常 RE 根因证明**。
- seed 写入栈由仅 site 改为 thread+site；after 使用实际当前线程，避免把另一线程的 before 取出后伪装成同线程。目标全局地址由显式 `seedGlobal` 配置提供，359 配置仍为 A8ED94。指令中间栈顶仅标为 `stack_return_candidate`，不能当作已确认函数调用者。多线程实际交错尚未动态验证。
- `re_capture_worker.py` 默认只接新启动进程，已有同目录游戏拒绝自动认领；多个候选拒绝猜测。显式 `--pid` 必须同时提供 `--created-time`。recorder 在静态预检前校验创建时间，原有附加前校验继续保留；输出显式标记 ungated-attach/gate-requested 与 initialization_capture_guaranteed=false。gate 握手成功也不代表覆盖整个进程启动。
- worker 超时只约束查找进程，不是整局录制时长。轮询可能漏掉初始化，**未接入主启动器自动开局**。RE_Capture.cmd 改用脚本自身目录定位 worker；仅开发轮询入口。
- 验证：86 项定向 pytest 通过（capture_worker/startup/flight_controller/rng_evidence/flight/diagnose/rng_invalid），JS 语法检查通过。没有启动 gamemd/Syringe、没有修改原游戏配置/EXE、没有提交推送。

下一步：在隔离副本复用 native gate 做真实游戏采集验证，随后继续攻击停机空指部场景的伤害/关联对象/销毁路径审计和触发/未触发对照。不能继续用 seed 差异替代行为导致的 RE。房主控制消息还未完成真实 TCP 往返、文件传输、主 UI 与生命周期绑定；已有打包器的 coverage 仅按人数，不能代表事件记录完整，后续必须细分。

## 恢复后续作：健壮性修复与 NP2 seed 追踪（2026-10-28）

- goal 已由用户恢复为active。本轮先复核暂停交接，完成两项实际进展：损坏/不完整初始化证据安全降级，以及对当前 CnCNet-Spawner-NP2.dll 的只读 seed 引用扫描。未启动游戏，未改原始EXE/配置。
- tools/re_rng_model.py::verify_initialization 现在会先验证 seed、250项table、disabled/i/j 的类型和范围；非法值返回明确 error，不会调用模型抛异常。新增 tests/test_re_rng_invalid.py 覆盖非法seed、缺失/损坏table和分析器降级。
- tools/inspect_np2_seed.py 绑定 NP2 SHA256 a0c23ecf...4404c9a，线性扫描可执行节并保存 docs/np2-seed-candidates.json。继续解码后已确认：RVA 0x687D 读取 Settings/Seed，返回值写入 NP2 EBX+0x1F4；RVA 0xA160/A167/A16C 经目标槽 [0x100321C8]=gamemd VA 0xA8ED94 执行 [A8ED94]=Seed。docs/np2_seed_trace.md 已修正早期“未确认”措辞。
- 这是一条当前NP2静态控制流证据：spawn.ini Settings.Seed → NP2 EBX+0x1F4 → gamemd.exe A8ED94。仍需记录其他seed写入路径及真实历史RE中的写入时序；公开 yrpp-spawner 源码只作语义对照。
- 昨晚的双人运行包含正常基线、seed+1受控失配和恢复seed对照，目的是验证“采集器能否把已知差异追到输入”，不是假设日常RE由seed造成。现实RE应优先比较事件序列、对象贡献、调用分支、字段写入和补丁时序；seed相同只能排除这一条链，不能排除其他状态差异。
- 采集器新增已审计的 gamemd 0x52FDF4 写入观察：在原始 mov [0xA8ED94],EAX 前记录旧值/拟写值，并在下一条指令入口确认实际值；分析器校验 before/after 配对。其他静态 A8ED94 XREF 仍未挂钩，不能宣称覆盖全部 seed 生命周期。配置审计显示新增窗口字节为 a394eda800，另有下一条确认窗口。
- 之前受控seed实验结论保持：不同seed输入分别重算出完整初始化状态，初始化→复制→首次使用吻合；这是某类差异的因果链验证，不是历史RE根因。
- 本轮未完成：当前NP2 seed写入的锚定反编译、真实历史4人RE闭环、生产C++采集、跨机器汇总、启动器按钮和性能测量。目标继续active。

## 暂停交接：2026-10-28（用户要求休息，停止继续实验）

本节是恢复入口，优先于下方历史记录。用户明确要求暂停工作并更新文档；实验已停止，本节保存后将goal置为paused。未完成总目标，不能标记complete。没有待轮询的运行会话，最近两次实验会话82162/12283及验证52345均已正常结束；暂停时Get-Process未发现gamemd/Syringe。没有提交或推送，没有修改原游戏目录中的配置/EXE。

### 本轮新增成果与证据

1. 已完成一次真实双客户端受控失配实验：只对第二端spawn.ini的Settings.Seed加1（585333145→585333146），通过原有游戏初始化流程生效，没有伪造SYNC文件或CRC。tools/test_re_probe_pair.py新增--seed-delta 0/1；两端都结束采集或到时才停止，避免第一端冻结时过早停止第二端。
2. 权威证据docs/re-probe-pair-seed1.json：共同frame0..256，共257帧CRC全部不同；首帧值3592281186/3428538072；两端mismatch-frozen，40266/40199行，0reported dropped/errors，无Syringe异常。生成真实SYNC0.TXT（324220bytes）和SYNC1.TXT（322835bytes）。自有进程已清理。原始目录D:/wenjian/moxing/qt5/waw-re-pair-20261027-seed1。
3. 从EXE359的65C6D0..65C777连续指令重建tools/re_rng_model.py：250DWORD种子展开、4轮混合；特别注意65C734是有符号SAR，不是SHR。常量表839644/839694；只用于已匹配EXE SHA256。tools/verify_re_rng_model.py用Unicorn执行原始机器码，32个种子（含边界值）结果全部吻合，见docs/re-rng-model-validation.json。不会调用运行中游戏RNG。
4. 分析器新增seed_expansion及seed_input_boundary：两个真实初始化参数585333145/585333146各自独立重算后与全部250项初始化表、状态头一致；初始化→复制源→目标→首次使用吻合。可解释初始状态差异来自不同的seed输入，不再仅报告表值不同。修改tools/re_rng_evidence.py、tools/analyze_re_flight.py、tools/re_diagnose.py，HTML新增中文解释。root_cause_confirmed仍false：为何种子不同仍需配置读取/上游写入证据，不能把实验人为改变当作历史故障根因。
5. 带新解释的报告位于D:/wenjian/moxing/qt5/waw-re-pair-20261027-seed1/diagnosis-seed-model/report.html；analysis/sources已复制为docs/re-probe-pair-seed1-analysis.json及-sources.json。原始run目录analysis.json是新增模型前生成的旧结果，复核优先用diagnosis-seed-model和docs副本。HTML未视觉复核。
6. 恢复seed一致另开对照：docs/re-probe-pair-seed-restored.json及-analysis.json，原始目录D:/wenjian/moxing/qt5/waw-re-pair-20261027-seed-restored；共同713帧（0..712）CRC全部一致，未生成SYNC。自有进程已清理。两次实验各有新GameID、重新编译DLL时间戳/哈希差异和自然运行时差异，因此不能声称是跨运行严格唯一变量反转；只可报告恢复一致种子后的独立正常对照。
7. 91pytest通过（startup/rng_evidence/flight/controller/event_payload/field_writes/diagnose/helper_process），git diff --check通过，仅有原有行尾提示。新增种子变更仅改单字段的测试、完整链条/未知EXE/初始化状态损坏不误归因测试。真实记录重算也已通过。

### 边界、待修项和恢复顺序

- 总体仍是Python+Frida开发原型和少量x86 C++启动等待DLL；没有完成生产C++采集器、启动器主按钮、多机自动汇总、性能预算和普遍RE判因。历史ZIP仍31事件93文本，早于359，仅作假设/回归材料。本次受控失配不是历史RE复现。
- 恢复时先检查新增verify_initialization的异常输入：初始化前seed被标为invalid时，initialization_origin仍可能把它传入initialize并抛异常；table为None等不合法结构也需安全降级而非让整个离线报告崩溃。当前真实样本合法，尚未覆盖此负面测试；不要误称所有恶意/损坏日志已处理。
- 暂停前尝试比较seed1/restored的spawn配置字段差异时，Python -c嵌套引号被PowerShell/传输破坏，命令SyntaxError，没有得到比较结果。应改用小脚本或here-string；不要把失败当作已验证单变量实验。如需更强反转证据，复用同一构建DLL和固定GameID、明确仅seed变化，再运行干预/恢复，避免不断复制数GB资源。
- 下一项核心工作：把seed实参继续追到实际NP2配置读取/全局A8ED94写入；现有本地Spawner源码只是线索，不等于当前NP2机器码证明。受控seed实验已验证一类因果链，还需追踪对局中途的写入、调用路径变化与对象生命周期，并以真实历史/玩家场景验证。
- 实验资源全部保留，最近新增seed1/restored各两份游戏资源，约再占12GB；此前还有a/b及多份单机副本。未删除；恢复时注意磁盘，不要无必要继续复制。不要提交大ZIP、实验副本或覆盖dirty rea子模块。
- 项目Python统一conda run -n waw2。暂停后不再启动游戏、分析、开发或后台任务；等待用户明确恢复。

## 最新续作入口：真实双进程联机采集（2026-10-27）

- 上一goal turn仅答复进度，属no progress；本轮已修改代码、运行真实双客户端、验证并保存证据，属progress。总目标仍active，未完成RE根因闭环。
- 新tools/test_re_probe_pair.py：复用启动器spawn生成器，两个隔离副本、127.0.0.1、UDP23194/23195、相同GameID/Seed/地图，Syringe真实启动。两端worker安装完成后barrier放行；同一gate DLL复制两端。不修改原游戏配置/EXE。
- 首次a失败保留docs/re-probe-pair-a.json：第二客户端提前正常退出，gate等待超时。EXE359连续指令确认6BBE56的CreateMutex/ERROR_ALREADY_EXISTS退出分支；本地yrpp-spawner源码SkipCreateAppMutex提供6BBEE3恢复边界，当前NP2无该配置字符串。诊断DLL新增6BBE56/5字节hook，仅环境WAW_RE_LOCAL_PAIR=1跳过单实例检查。这是测试副本改动，不是生产修复。
- gate新增Accepted/Expired事件：只有原生等待函数确认WAIT_OBJECT_0才算release成功；超时/无确认均失败。build_gate新增EXE审计和52BA60 b8302f0000、6BBE56 68140f8400校验。ack路径由b实测；超时分支仅Python模拟测试，未独立等待30秒验证C++超时路径。
- 权威成功docs/re-probe-pair-b.json、-analysis.json、-initialization.json。原始目录D:/wenjian/moxing/qt5/waw-re-pair-20261027-b；match loopback-5b65f0ff46454173b1765a47ce831cb6；gate SHA256 bc8f041ea7d208cf9951daa9ddb33d43a976e694dee3d7a0f48531eb1fe3a737。client0=57289行/frame0..688/689 CRC；client1=57327行/frame0..689/690 CRC。共同689帧CRC全部相同，无mismatch；两端stopped、dropped0/errors0、release_acknowledged=true、无Syringe异常、自有进程全部清理。
- 两端5对init/2对copy/1首用快照，最后seed均585333145（与spawn一致），caller gamemd+12FE1C，copy+12FE2C，初始化→复制源→复制目标→首用均完整状态吻合；跨端首用表/索引/禁用标志相同，随机连续性检查无发现。不据此推断历史RE原因。
- 同机两个真实网络会话客户端，不是两台电脑/远程网络/玩家操作验证。无AI，UnitCount1，正常同步对照；没有主动制造差异、没有复现历史RE。CRC一致不证明全部内部状态一致，root_cause_confirmed仍false。
- 88pytest通过，新增ack模拟、超时竞态拒绝、双端spawn端口/共享输入测试。git diff --check通过（行尾提示）。最后仅新增build_gate字节检查和报告异常降级后跑pytest，没有重跑b样本；C++/采集核心未变。
- 下一步受控差异实验：在隔离双端、已知注入位置/时刻/输入条件下验证能否从首个CRC分歧回溯上游写入，必须区别真实历史RE根因。随后跨机器、多玩家行为、生产C++及启动器集成。仍不能宣称普遍自动判因。
- a/b各两个游戏目录，新增约12GB，保留证据；避免无必要复制。当前无运行session/测试游戏。未提交/推送，保留dirty rea与历史ZIP。

## 最新续作入口：真实359单机采集 + x86启动等待点

- 上轮v10有代码与验证，属于progress。本轮首次完成实际Syringe加载后游戏模拟采集，仍未完成多人RE闭环；目标active。读取本节优先于旧“未执行真实模拟”。
- 新tools/test_re_probe_game.py在全新副本运行，复制52项root资源及Shaders；原game目录/配置不修改。只接受PlayerCount=1、无Other远端段，默认无外部对局。窗口GDI800x600、静音、GameSpeed4；全部自有进程退出后保留副本证据。Syringe沿用shell历史命令。最初副本的INI重写/资源遗漏导致0x4F4792异常，对照不附加也异常；保留字节修改INI并补资源后baseline2正常。未独立证明具体哪项副本差异是原因。
- 普通附加probe2共43681行，首用i9/j112，初始化缺失；start_frame0不等于初始化完整。新tools/re_start_gate.cpp和.py：仅在副本编译/安装x86 DLL，由Syringe于52BA60调用，随机token named events，最多30s等待Python record(on_ready=...)。先装hooks、创建输出再放行。C++仅是诊断等待点，不是生产采集；超时竞态尚未独立观测，不能宣称生产保证。
- 权威成功：docs/re-probe-game-gated3.json、docs/re-probe-game-gated3-analysis.json。副本D:/wenjian/moxing/qt5/waw-re-validation-20261027-gated3；37683行，frame0..79，5对init/2对copy/7708rng/29960range-result，0reported dropped/errors，配对和连续性无问题，stopped，Syringe无异常，自有进程全部结束。实测seed10670859经caller+12FE1C到临时状态，copy#11/#12到Scenario，first-use#15完全匹配i0/j103。无CRC事件，单机模拟帧推进已由其他事件证明，不能证明联机CRC路径。
- gated2曾遭manifest替换WinError5，报告失败和count mismatch已保留；save_manifest新增只对Windows5/32/33有界8次重试，旧有效JSON不删，gated3复测通过。record新增local_validation选项，metadata capture_scope local-validation/participants1；分析器拒绝其作为多人对局。早期probe2/gated的participants2是历史测试伪占位，不能当多人证据；旧no-simulation-observed只是旧工具按CRC误分类，保留原文件并在文档纠正。
- 85pytest通过，新增tests/test_re_startup.py测INI保留、远端配置拒绝、ready顺序、单机证据拒绝、manifest transient/permanent失败。当前probe JS未变化，v10旧image/runtime报告仍适用，但控制器已新增ready和保存重试。未修改主启动器按钮，也没有将WawReGate.dll放原游戏目录；不提交/推送。
- 所有exec会话已结束，无需继续等。副本waw-re-validation-20261027-*保留（每份数GB），不要误当项目源文件或提交。后续优先多人CRC路径、真实同局握手、成本对照与生产采集；种子/初态本次真实链条不是根因确诊。

## 最新续作入口：v10 初始化临时对象与复制链（2026-10-27）

- 上一轮v9已改变代码、完成实际验证，分类为progress。本轮继续推进总体目标，尚未完成。对用户回答工程进度约30%～40%，不是统计或测试通过率；真实多人根因确诊闭环尚无已验证案例。
- 复用Ghidra现有gamemd_re工程，-process gamemd.exe -noanalysis -readOnly，tools/TraceRngInitialization.java导出 docs/rng-initialization-ghidra.txt（10函数，EXPORT_COMPLETE）。JDK实际目录 D:/Application/REA-Infantry/jdk-21/PFiles64/Eclipse Adoptium/jdk-21.0.12.101-hotspot，JAVA_HOME只在本次子进程设置。REA MCP binary_session确认无open target、Ghidra未配置；未修改配置/rea。
- 重要新证据：52FE17/52FE66以栈上临时对象调用65C6D0，读取A8ED94 seed；52FE31/52FE80 REP MOVSD复制253DWORD至[A8B230]+218。另两路复制到886B88。Scenario构造6832C0内部6832CF seed0初始化先于52BA94全局注册；不能以当前Scenario指针筛选构造。Ghidra引用由当前EXE从确定入口连续解码复核；audit新增窗口，2519指令36点。
- profile=359-rng-crc-events-v10，默认31/objects37窗口。新增初始化entry/return全表与seed/caller；复制前位置52FE2C/52FE7B（MOV ECX,253），后位置52FE33/52FE82。避开REP两侧仅相隔2字节的重叠挂钩。保留所有initializer以捕获临时对象；复制点限定真实Scenario目标并检查完成ECX/EDI。
- re_rng_evidence提供配对验证和initializer→copy-source→destination→first-use候选关联，完整状态比较、本机地址关联，明确复用/未观察写入风险。report中文展示seed、caller、复制位置及不吻合缺口。root_cause_confirmed仍false；同地址重置和读档还没完整串入连续性，不得假称覆盖。
- 78 pytest passed；x86夹具27事件，真实采集器在Scenario空指针期间记录临时初始化并成功关联后续复制/首用，0 reported dropped/errors；实际359未resume映像37窗口安装/恢复通过。完整夹具证据新增docs/re-probe-runtime-test.json，映像证据docs/re-probe-image-test.json，probe hash f24bf5d85436044124973b5c47682125a1f5e54a9464b4fdedcd4ef6879ab50a。运行工具新增--output，保留完整证据并打印精简摘要。这些均不是多人验证。
- 后续优先：查A8ED94写入来自启动器/网络会话/地图加载何种条件；将采集在实际初始化前启动，解决启动器补丁兼容；通用生命周期/真实多端记录、性能与C++层。不能无限依赖合成验证。当前没有活跃Ghidra进程需要等待；不提交、不推送，保留dirty rea及历史大ZIP。

## 最新续作入口：v9 + 可运行诊断入口（2026-10-27）

- 上一轮仅答复“记得历史 ZIP”未改变权威状态，属于无进展；本轮已恢复实际代码、运行验证与文档更新。总体目标保持 active / 未完成，不应以已有测试通过代替根因诊断完成。
- 当前 profile=359-rng-crc-events-v9。re_flight_probe.js 增加 first-observed-use 的 rng-state（禁用标志、i/j、250 DWORD 表、线程/调用来源、epoch）；direct/ranged-step 关联 state_seq/state_epoch。仅地址变化或观察到帧倒退会建新 epoch，相同地址原地重置未覆盖。表快照不是 seed、不是原子快照，也不能恢复此前历史。
- 新 tools/re_rng_evidence.py 校验快照及关联、比较各端相同首用上下文的完整状态。analyze_re_flight.random_continuity 用快照填充全部已知槽位，能发现尚未使用的槽位被未观察写入改变；连续性错误和多 epoch 均降级。report.html 有中文“随机状态的追溯起点”，根因仍不确诊。
- 新入口（承接前轮未记录到文档的代码）：tools/re_diagnose.py API analyze_to_report(paths,new_output)，生成 report.html/analysis.json/sources.json；RE_Diagnose.cmd；RE_Diagnose_GUI.cmd；launcher_lib/ui/re_diagnosis.py 独立 Qt/QThread 窗口；WAWlauncher.py --waw-re-diagnose 通过 helper_process 早期路由。没有主界面按钮、没有全体自动采集/交换、未验证打包版本。
- 当前验证：73 项 pytest 通过（10 项新快照测试 + 前轮 63 项）；自有 x86 Frida 夹具23事件、完整表与引用验证通过，0 reported dropped/errors；真实359未恢复运行进程的32窗口安装/恢复通过，子进程已结束，见 docs/re-probe-image-test.json。当前 probe hash bd85fdd3b50da3b6fbcde8c094031d442a9a3e41004094e9564be2c49383fd0d；旧v8 image报告已由实际v9复测替换。没有真实游戏模拟/多人验证，安装计时不是运行开销。
- 已读取下一步初始化证据：Phobos/Phobos/YRpp/Randomizer.h 将构造指向65C6D0，ScenarioClass.h的Random位于+218；已有精确EXE审计窗65C6D0..65C77A显示i=0、j=0x67、250次表写入、禁用字节清零，原始入口栈+4为seed（函数sub esp,14加4次push后从esp+28读取），ret4。尚未新增构造hook；构造期间Scenario全局指针可能尚未指向对象，不能简单使用当前state()筛选而漏掉构造。应追查构造调用点、Scenario全局赋值与生命周期后再设计关联。
- GUI原生Windows渲染正常，截图位于 %TEMP%/waw-re-dialog-native-review.png。前轮offscreen截图是空文字，已用原生平台实际复核；没有为测试伪改字体。HTML还没有浏览器视觉核验。
- 下一轮应优先推进真实初始化/seed/reset入口证据或启动器采集生命周期，再接多人受控记录；不要把更多合成小测试当作真实根因证据。仍需C++生产采集、对象生命周期/写入覆盖、性能和多端验证。历史ZIP依旧31事件93文本，版本早于359，仅作线索。保留未跟踪大ZIP、dirty rea；不提交或推送。

## 最新续作入口：v8（2026-10-27，覆盖下方旧版）

- profile=359-rng-crc-events-v8。writerFunctions 观察 GoOnline 452260、GoOffline 452360 进入/返回，记录 caller、入口字段、对象身份、最终HasPower与写入次数。field-write-before 关联 writer_seq；Temporal 两个写入点就在函数入口，从原始ESP读返回地址。JS writerStacks 维护嵌套，每个已采写入要求对象与对应入口一致。
- 分析器校验 writer entry/return 与写入身份，writer_evidence 附 caller/writer_entry/entry_guard。GoOnline 条件 power==0 && +504==0；GoOffline 条件 power!=0 && (signed type+EE4>0 || type+1573!=0)。这是入口快照+静态路径预测，不是分支命中实测；+504业务语义未确认。
- 52 tests passed；独立 x86 Frida夹具22条事件，验证调用者、入口条件、写入前后、返回和后续工厂筛选关联；0报告错误/丢弃。默认预检26窗口，objects32。现有 gamemd 进程检查结果为空，本轮没有启动游戏或联机验证。
- 目标仍未完成。后续不应无限增加只针对工厂的微型探针：需补真实359加载兼容/观察开销验证、通用对象生命周期/初始状态及其他类根因路径；把已有分析API接入可执行诊断入口/启动器工作线程。C++生产采集、多端汇总、真实根因复现/修复验证仍未实现。旧SYNC与历史ZIP不能补回未记录执行。

## 最新续作入口：v7（2026-10-27，覆盖下方历史版本）

- 当前 profile=359-rng-crc-events-v7。新增 field-write-before/after，采四条 HasPower(+0x660) 写入：DisableTemporal 4521C0→4521C7、EnableTemporal 452210→452217、GoOnline 452287→45228D、GoOffline 452393→45239A。写前保存旧/拟写入值，紧随指令后读取实际值并按 before_seq 配对，不能把 pre-store 当实际写入。
- factory-check 增本机 pointer；分析器 writer_evidence 将 power-state-660 消费点与之前最后一次已确认写入关联（本机地址+ID+虚表），输出函数/位置/序号/旧值/确认值/消费值和事件上下文。matches_consumer=false 表示未解释变化；无记录不等于无写入。销毁/地址复用和遗漏写入仍未排除，root_cause_confirmed 仍 false。
- 位移字节候选搜索另发现构造初始化 0x43B882 和更新写1 0x44FC49。只确认前者来自构造地址范围，后者附近一次任意起点解码有错位；未把这两点加入 hook，后续必须从确定入口连续验证。当前覆盖还缺读档/批量写入/模块补丁。四条写入函数的上游调用者也需追，不能止于函数名。
- 验证47 passed（新增 tests/test_re_field_writes.py）；独立x86 Frida夹具20条记录，实际 +0x660 从1写0→工厂输入0→返回null，零报告丢弃/错误；外层合成分支不代表真实游戏业务。静态审计2303指令/32点；默认hook预检24、objects30。没有真实游戏联机验证，完整目标继续未完成。
- 下一步可沿 GoOffline 上游调用条件与+0x504/类型电力字段追查，或补构造/销毁的生命周期；需尽早验证实际359挂钩和成本，最终C++采集及Qt按钮、多端汇总仍待落地。历史ZIP仍为线索语料，不能由本次合成测试断言其根因。

## 最新续作入口：v6（2026-10-27，覆盖下方历史版本）

- 生产虚表 +0x94 已明确为 FindFactory：四类 type 构造函数主虚表该槽均为 0x5F7900，返回建筑指针或 null。新增 tools/audit_factory_path.py 与 docs/factory-path-audit.json 保存字节证据；不把它笼统称作布尔资格函数。
- profile=359-rng-crc-events-v6。新增 FindFactory 入口与七个条件输入观察，精确配置在 record_re_flight.configuration.factorySites。通过 factory-enter/leave/check 关联生产 input_seq，采候选 ID、vtable、索引、left/right/op、预测 rejects_candidate。仅追生产返回地址 0x4FA43E；其他或递归调用用未追踪标记隔离，不能继承外层上下文。
- 七点：0x5F7933 候选+0x81；0x5F794E 类型+0xEB8 vs EAX；0x5F7962 候选+0x660；0x5F797A 虚方法返回 vs0x13；0x5F7983 候选+0xB4 vs0x13；0x5F79A8 CanBuild 返回 signed<=0；0x5F79BB owner masks。后续占用/海军/主工厂路径仍未全采，字段上游写入者尚未定位。
- 分析器 factory_boundary 比较候选过滤输入，身份或序号不同改报遍历问题，校验谓词/调用上下文。仍需补全重入实际运行验证、相同命令多次查找对齐和字段生命周期，root_cause_confirmed 仍 false。
- 验证：39 passed（test_re_flight、test_re_flight_controller、test_re_event_payload）；独立 x86 Frida 夹具 18 条记录、无报告丢弃/错误，验证候选字段和工厂 null 返回。配置预检窗口 16/22；主静态审计 2185 指令、28 点。没有真实 gamemd 附加/多人联机测试。目标仍未完成，下一步追这些状态的写入或进一步追 0x4F7870 的有效分支，并尽早补实际游戏兼容性/成本验证。

## 最新续作入口：v5（2026-10-27，覆盖下方旧版状态）

- 当前 profile=359-rng-crc-events-v5。增加 re_event_payload.py：对精确 359 哈希解码 Place/Produce/Suspend/Abandon/SellCell/AbandonAll 已验证参数，忽略未用尾部，将 naval 按非零布尔值规范化。字段语义命名依赖本地 YRpp，实际读取偏移已按 EXE 核验；类型索引尚需有效游戏配置身份。
- 关键静态发现：Produce 分支 0x4C711B 跳到 0xB9EE80，经 0xB9EE97 调 0x4FA350。其 0x4FA438 调 type 虚表 +0x94，0x4FA43E TEST EAX,EAX，0x4FA445 非零转 0x4FA46A，零落到 0x4FA447。没有证据证明该分支造成任何历史 RE。
- 记录器加调用前 0x4FA42A、返回后 0x4FA43E；event-call-input 与 event-branch 通过 input_seq 配对，保存调用前虚表目标、返回值、谓词和预测路径。分析器加 event-payload-input-divergence 和 event_branch_boundary，校验输入/返回关联，使用父链和 dispatch ordinal 防止重复命令误对齐。调用参数/分支不同仍需上游写入与受控实验确认根因。
- 静态审计 2052 条指令、20 个点，保存原生分发表；默认 8 个 hook 窗口，objects 为 14。独立 x86 Frida 夹具捕获 15 条记录，调用前/返回配对及原有用例通过，RESULT 3 6 123 4 5 12 8。测试入口增加 tests/test_re_event_payload.py，运行时夹具仍不是游戏验证。
- 下一步优先：从实际虚表目标继续追 +0x94 方法内部的有效状态/条件；加入类型/规则身份、对象字段写入者；验证同局多端与真实 359 挂钩兼容、成本和初始状态；最终生产 C++、Qt 按钮、多端证据汇总仍未完成。不要将现有生产分支样例当成通用根因分析的完成标志。

## 最新续作入口：v4（2026-10-27，覆盖下方历史状态）

- 已完成原生事件入口 0x4C6CB0 进入/返回采集，profile=359-rng-crc-events-v4。事件含类型/house/事件帧/执行帧/来源和 opaque 104 字节 payload。按线程记录父事件与 RNG、CRC、对象输入关联；不把原始 payload、进程指针或本机 seq 作为跨端命令语义相等条件。
- 分析器输出 event_boundary、RNG event_contexts；校验上下文嵌套，排除第一处 CRC 差异之后的事件。嵌套是调用关系证据，不是根因证明；root_cause_confirmed 仍为 false。
- audit 新增事件入口窗口；重建 docs/sync-binary-audit.json 与 sync-debug-plan.json：1741 条指令、18 个验证观察点，默认 6 个 hook 预检窗口、--objects 12 个。
- 修复控制器：磁盘模块哈希移至挂钩前，启动时映射变化的模块哈希置为未知；人工停止与失配冻结分开，stop 最后批次的失配不会被普通停止覆盖；size-limit 不被失配状态覆盖。后续模块变化、退出期间最终批次丢失和线程透明性仍需继续验证。
- 验证命令：conda run -n waw2 python -m pytest tests/test_re_flight.py tests/test_re_flight_controller.py -q（25 passed）；conda run -n waw2 python tools/test_re_probe_runtime.py（独立 x86 夹具，13 条事件，RESULT 3 6 123 4 5 12 8，零报告错误/丢弃，嵌套指令和返回后 RNG 上下文清理通过）。没有真实游戏附加/联机测试。
- 下一步：核实事件类型有效载荷和两条调用路径的队列来源；追不同命令/对象字段到实际写入者与分支；补 RNG 初始/重置状态和保存读档纪元，测真实游戏兼容性与开销，最终落地 x86 C++ 采集和 Python/Qt 分析入口。当前只是可运行开发原型，完整目标未完成。历史 ZIP 保留为 31 组、93 份文本线索；不要复用下方被撤回的 94 份和错误地址结论。

## 当前续作入口（2026-10-27，独立复核后覆盖旧摘要）

最新增量：profile v3 现采 RandomRanged 入口 0x65C7E0 与内联 XOR 写入前 0x65C84B；之前仅 Random() 入口会漏掉范围随机调用。--objects 可选记录前三个 CRC 集合的候选对象 ID/坐标与独立贡献，并按调用/集合/遍历序号关联；分析器剥离继承 CRC 差异，识别对象顺序不一致。新增 RNG 已见槽位/索引连续性检查，但重置/遗漏/并发仍是未知。17 个离线回归用例；不应把开发原型称作完整判因或生产采集器。

先读 docs/re_flight_recorder.md。已新增 tools/audit_sync_binary.py，从匹配 SHA-256 的当前 EXE 连续解码并验证 17 处指令；修复 make_sync_debug_plan.py 的重复键/旧地址，重生成计划。0x64731C 实为 CALL，入表点在 0x647334；0x64DE54 写最终累加器，0x64DE70 调用 0x650A90。该函数会再消耗 Scenario.Random，不能叫无副作用报告路径；直接指令不支持旧“重置主累加器”描述。

历史 ZIP 重新逐成员核验：31 个事件、93 份文本；第 94 个是 SYNC355.0.jpg，旧索引误计并污染 section 频率，现已过滤重建。旧 94 份与对应频率结论撤回。

新增可运行开发原型：record_re_flight.py + re_flight_probe.js 记录各端 RNG 调用来源/输入/结果、CRC 与失配；analyze_re_flight.py 提供启动器可调用 analyze(paths)。8 个回归测试及独立合成 x86 程序真实 Frida hook 测试通过；没有真实 gamemd 联机验证，没有生产 C++ DLL 和按钮。分析结果最多定位执行分叉，root_cause_confirmed 始终 false；尚未抓对象字段写入/命令分发/分支因果。切勿把本原型称为完整根因工具。后续继续真实目标兼容性/采集成本验证，扩展上游记录，而非停留在 CRC 对比。

REA MCP 已连接但 Ghidra provider 环境未配置；本轮用本地 Capstone + PE 文件字节完成复核，没有重新配置 MCP 或改动 rea 子模块。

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
# 本轮提醒：非确定性行为 RE 与多端证据蓝图（2026-10-28）

用户提供了一个重要的真实场景：某玩家攻击空指部，而空指部上恰好有飞机时可能 RE，但并非每次触发。该模式应按“条件分支/对象状态/执行顺序”调查，不能把它归因于 seed。后续专项记录至少需要关联：攻击命令、目标建筑对象、停放飞机对象、伤害与占用状态、飞机移除/转移、补丁写入、命令序号和各端首个 CRC 分歧。偶发性本身是需要记录的结果（触发/未触发及前置状态），不是证据不足时可以忽略的噪声。

## 未来功能蓝图：每端采集，房主汇总

1. 启动器在所有玩家启动 gamemd.exe 前生成同一个 `match_id` 和采集版本，并自动启用本端 recorder。每端保存 `manifest.json`、追加写入的 `events.jsonl`、关键 SYNC 文件和模块/配置哈希；采集器必须在 RE 弹窗前已经运行。
2. recorder 只做低开销事件记录：命令与执行帧、对象身份/类型、关键字段写入、随机数调用、CRC 输入贡献、线程/嵌套上下文。它不依赖 RE 弹窗后才启动的监控进程，因为那时因果链已经丢失。
3. 房主的现有 RoomServer 作为控制面：开局广播 `match_id`、采集版本和参与者列表；各客户端在 RE 或退出时发送“证据包已就绪”的元数据。大文件通过分块 TCP 或玩家选择的共享目录转交，不能把完整日志塞进现有 64 KiB JSON 消息。
4. 房主只负责收集和调用离线分析器，不把房主端的状态当成全局真相。分析器先校验所有端的版本、哈希、`match_id`、序号连续性和文件摘要，再找首个共同帧分歧，回溯到该帧之前的事件、对象、字段写入和分支输入。
5. 输出分级：`insufficient-evidence`（缺端/丢记录）、`execution-divergence-localized`（已定位首个执行分叉）、`root-cause-candidate`（存在可重复的输入→写入→分歧链）、`root_cause_confirmed=false` 直到修复或受控复现证明该链。历史 SYNC 只能作为筛选/回归材料，不能还原未采集的因果链。

当前已提供 `tools/re_case_bundle.py`：房主收齐各端目录后可执行 `conda run -n waw2 python tools/re_case_bundle.py --output case.zip player0 player1 ...`。它校验 `match_id` 和唯一 `client_id`，记录每端 manifest/events 的 SHA-256，并把缺少的玩家标记为 `coverage=incomplete`，不会把不完整证据误报为完整对局。

现有 `RoomServer`/`RoomClient` 已增加轻量控制消息：客户端发送 `re_evidence_ready`（match、client、状态和摘要哈希），房主可发送 `re_evidence_request` 要求客户端准备上传。消息只传元数据，文件仍由外部共享目录或后续分块传输承载；服务端会拒绝未知字段、超长摘要和过大文件列表。

另有独立命令入口 `RE_Capture.cmd`，调用 `tools/re_capture_worker.py` 等待指定游戏目录中的 `gamemd.exe` 并附加 recorder。它是开发诊断入口，普通轮询可能错过进程早期初始化；生产接入必须在 Syringe 启动前使用已有原生 gate，不能把这个 worker 的轮询模式误当成完整因果链保证。

该方案能回答“哪一端、哪个命令、哪个对象和哪个字段先不同”，再结合多次触发/未触发样本判断为何不是 100% 触发。第一阶段仍使用 Python + Frida 原型验证覆盖；稳定后将 recorder 核心替换为 x86 C++ DLL，Python 保留打包、校验和分析，Qt 启动器负责按钮、生命周期和房主汇总。
