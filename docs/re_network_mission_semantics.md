# EXE359网络任务语义与通用诊断：2026-10-31

## 已落实到代码

tools/re_event_payload.py为type4普通MegaMission增加解码，直接被analyze_re_flight的事件边界、上游事件上下文使用。此前普通攻击/移动任务均是unsupported-event-type，导致原始payload不同也无法判定是有意义的输入差异还是未初始化尾部；现在能比较source、mission、target、destination、follow。它只定位分叉前的命令输入，不宣称队列来源、字段写入者或根因已证实。

planning字节等于1会走独立0x637E00路径，仍返回unsupported-event-variant；type5也保持不支持。未审计分支不按普通任务解码。此解码覆盖明确读取字段，不证明下游所有虚调用及扩展均不读取别的字段。

## 静态证据

使用既有Ghidra gamemd_re数据库readOnly/noanalysis导出：network-mission-producer-20261031.txt。原始EXE SHA256仍为0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba。导出包含0x6FFBE0原生任务生产者、0x6E6E20目标解析，原有mission-network-ghidra.txt包含0x646E90入队和0x4C6860构造。

事件载荷从event+7开始：source在payload+0(kind+4)，mission在+5，target在+7(kind+11)，destination在+12(kind+16)，follow在+17(kind+21)，planning在+22。构造写入0x4C6860..0x4C68DD。空kind时ID无意义，padding(+6及尾部)不作为普通路径差异。

当前文件机器码的接收端普通任务入口为0x4C71CA；+0x1D与1比较后决定规划路径。0x4C729F比较mission==7，并对已执行7且关联相同destination的情况提前返回。0x4C73AA调用虚表+0x4A4转换任务，0x4C73B9再调用+0x1E8排队。0x4C7458..0x4C7467读取event+0xE并调+0x3C8；0x4C746F..0x4C747C读取event+0x13并调+0x480。故target和destination不能互换，不能假设mission7直接等于单端调用的完整语义。

机器码窗口：network-mission-dispatch-audit-20261031.json、network-mission-entry-candidate-20261031.json。注意前者附带的walk从0x4C718C开始，实际是相邻其他分派路径，不能作为MegaMission CFG；只使用其中有明确边界的0x4C7225窗口和构造窗口。早期network-mission-fields-20261031.json从0x4C7200起的前几条错位解码无效，保留为探索记录，结论使用后续对齐入口。Ghidra反编译函数边界不完整时，不能用其BODY显示范围替代已校验指令窗口。

0x6FFBE0生产者先处理规划/提示路径，然后把参数target/destination各自打包；0x6FFDE6调用0x646E90。未直接调用生产者做实验，避免其额外提示/规划分支混入现有基线。

## 验证

tests/test_re_mission_payload.py覆盖字段区分、空目标ID规范化、未用padding、不支持规划/type5，以及通用分析器在目的地不同且随后CRC不同时输出event-payload-input-divergence、root_cause_confirmed=false。padding不同而语义相同不产生该边界。

tools/verify_re_mission_payload.py读取两端capture-1d0e188c5f84真实归档，将新解码与已验证实验的独立语义解码逐条对照：两端各六条攻击一致。输出network-mission-decoder-validation-20261031.json保存输入manifest/events哈希和具体命令。只验证真实Attack，不证明Enter/停机已运行。

## 仍未完成

### 本日后续：实际任务转换调用链

新增re_mission_probe.py/js，在隔离network_fixture模式安装四对调用前/返回后探针：convert 0x4C73AA→0x4C73B0、queue 0x4C73B9→0x4C73BF、target 0x4C7467→0x4C746D、destination 0x4C747C→0x4C7482。安装前以EXE SHA和已导出机器码检查每个覆盖窗口；记录实际虚调用方法、接收对象候选ID/vtable、任务/待排队任务、参数、原始event_seq及返回对应before_seq。没有开启到普通用户采集，不改变既有profile默认范围。新增JS随capture归档和哈希。

真实capture-3425ec01cd10，报告re-network-mission-transitions-20261031.json；双方共同0–1260共1261帧CRC一致，零原生异常、清理恢复通过。严格校验re-network-mission-transitions-validated-20261031.json确认每端六条攻击，每条convert→queue→target→destination及对应返回都位于同线程同帧的网络事件入口/返回之间，接收对象身份候选一致，两端归一化调用状态完全一致。

首条命令frame72：convert返回1；queue入参mission1/force0，queued_mission从-1变成1；target入参为机场候选ID1098436；destination为null、force1。实际虚调用RVA分别0xdf0e0、0x1b35e0、0x2fcdb0、0x341970。记录当前mission仍0，不等同于事件内已经执行完整攻击。目标/目的地只记录实际传入参数，尚未读取并验证对应最终字段，不能声称已经捕获这些字段的确切写指令。

validate_re_mission_transitions只对当前四调用Attack夹具验收；缺返回、错线程、错事件、对象ID变化、转换结果没有传入queue等拒绝。候选ID/vtable检查不排除同址同ID复用，调用前后值也不能代替完整生命周期/写指令证据。Enter可能有不同提前返回，不能强套这四步要求。

双端停机需要合法受控飞机与可一致创建的机场。此前Neutral飞机没有合法玩家所有权，不应发送玩家操纵它的命令来冒充正常联机。机场预置对CurrentPlayer的加载特殊条件也未解决。下一步审计归属/创建或使用正常同步生产放置流程，再在真实网络任务进入点记录派发对象、转换任务及destination的实际输入与返回，将“命令→字段变化→radio关联→伤害”串起来。

当前目标仍是通用多端首差及上游写入诊断；本轮改进适用于攻击、移动等多类事件，不限定机场案例。真实RE根因、生产C++采集成本和房主完整汇总尚未验证完成。
