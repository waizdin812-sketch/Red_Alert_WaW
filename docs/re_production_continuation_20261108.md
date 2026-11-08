# 2026-11-08：承接工厂采集与 UI 优化

最新状态以 [生产指令写入与停止录制修正](re_production_writes_20261108.md) 为准：真实双进程 133 对写入、2,410 个共同 CRC 帧一致，新增工厂创建代际和实际指令输入/确认值，修正字节写入高位误报与运行中卸载路径。自然 RE 根因仍未确诊。下文为此前阶段记录。

最新进展见 [真实双进程生产链验证](re_production_live_validation_20261108.md)：已实际执行生产、暂停、恢复、取消、再次生产及完成待放置，2,406 个共同 CRC 帧一致。报告及双方实录 ZIP 位于 debug/re-production-live-20261108/。本页后文“真实双端生产尚未完成”是此前状态；具体写入根因和完整生命周期仍未完成。

基线：用户提交 `2ab54f2`（RE分析）。此次保留新增工厂探针、滚动存储、退出后附件归档和房间 UI，继续补离线解释链。整体目标仍在进行，不宣称完成通用 RE 判因。

## 本轮实现

- 新增 `tools/re_production_evidence.py`，由 `analyze_re_flight.analyze()` 在首个共同 CRC 分歧处调用；每端以本端对应 CRC 的本地序号为截止点。
- 校验 production-enter / production-leave 的调用序号、线程、父调用、函数名和本地工厂身份；追 event_seq 到已解码的原生命令链。返回在 CRC 之后或入口已轮换掉，不作为完整的事前调用证据。
- 跨端以执行帧、语义命令链、函数调用路径及候选工厂/所属方关联。插入其他工厂调用不会把后续行整体错位；同一锚点有重复调用时明确无法唯一配对。seq、指针、线程 ID、原始未验证参数不直接作为跨端相等条件。
- 区分“已观测入口输入不同”和“已观测入口相同、返回后出现差异”；输出每端前后字段、变化列表、调用来源 module+RVA、事件与调用本地序号。四端均保留各自值，不指定房主为真值。
- HTML 报告新增“生产命令 → 函数调用 → 字段变化”，展示人可读字段变化及可展开证据。来源清单与报告保留 `evidence_origin` 标识，用于明确合成示例。既有差异索引继续保留。
- 修正房间保留测试夹具：补入用户新增的运行附件归档调用，并检查每次游戏结束均调用归档。未删除或绕过实际归档代码。

## 可使用入口

- 源码入口仍为 `RE_Diagnose_GUI.cmd`；启动器原“RE 记录分析”调用同一分析器。
- 调用函数：`tools.re_diagnose.analyze_to_report([各玩家capture目录], 新输出目录)`；ZIP 使用 `tools.re_case_bundle.analyze_bundles([各玩家zip], 新输出目录)`。
- 本轮目录式构建位于 `debug/re-launcher-dist-20261108-production/StartGame/StartGame.exe`，诊断模式参数 `--waw-re-diagnose`。必须保留同目录 `_internal`；不是单个 EXE 可独立拷走。构建与实际界面验收结果见本文后续记录。
- 四人合成示例：`debug/re-production-chain-example-20261108/`，含 player0–3 的目录及 ZIP，推荐报告 `report-with-origin/report.html`。两端 balance 从100变80，另两端从100变70，演示如何连到命令与函数。**这些是生成的测试记录，没有启动四个游戏，不能作为历史 RE 或真实生产故障复现。**
- 真实双进程 Seed 证据仍为 `debug/re-seed-demo-20261031-v6/player0.zip`、`player1.zip`。不能把本轮合成生产示例替代成真实游戏验证。

## 已完成验证

- `conda run -n waw2 python -m pytest -q tests -k 're_ or multiplayer_match_room_retention'`：384 passed，195 deselected，9 条现有无效转义警告。
- 补充来源显示与 HTML 转义后：`conda run -n waw2 python -m pytest tests/test_re_production_evidence.py tests/test_re_diagnose.py tests/test_re_room_collection.py -q`：24 passed。
- 包括真实 localhost TCP RoomServer + 三 RoomClient 的合成证据传输、正常结束不触发 RE 报告、跨局/旧房间回调隔离、迟到证据更新报告；这不等价于四台物理机器游戏验收。
- 新增生产分析用例覆盖异进程指针/序号、入口既有差异、出口新差异、插入调用、重复锚点、嵌套链、错误线程/父链、CRC 之后返回、截断快照、未知命令、模块身份差异、四端值、显示截断和 HTML 转义。

## 不能据此声称什么

当前仅有调用前后状态，没有证明函数内哪条指令写错；隐藏输入及尚未解码的函数实参仍可能不同。工厂 ID 是候选身份，未覆盖完整创建/销毁代际；同帧多函数间没有证明全局因果先后。父调用变化可能包含子调用结果，不把每个差异称为独立原因。

旧记录未采集的历史不能补造。`docs/RE/1108` 的首次失步根因仍未确诊；已知报告阶段的 Factory.GetCRC 崩溃应与首发 RE 分开。分析器保持 `root_cause_confirmed=false`，本轮不增加未经验证的游戏地址或修改 gamemd.exe。

## 后续优先项

1. 在隔离副本的真实双端对局执行普通/批量生产、暂停、取消、队列满、完成交付，对照本报告中预期的完整链，避免只看合成测试。
2. 验证工厂创建/销毁和候选 ID 复用；审计实参语义并补上具体字段写入/条件分支，缩小“函数内未知”的范围。
3. 检查长局滚动导致的上下文缺失、传输容量和退出尾部保全，测真实开销。
4. 多机器房主汇总验收；缺端、上传失败/确认、迟到记录和退房路径仍需进一步完善。

## 本轮构建与验收边界

最终目录构建成功，EXE SHA-256 为 `74d3ec98060d40ae358d97d1b753968ac1a7f08b9a32ba7864157a4132d990cf`。已检查打包归档包含新生产解释模块、来源标识代码、生产 JS、滚动模块、原生 gate 与两份真实 Seed 演示 ZIP；资源与源码文件逐字节一致。核验产物：`debug/re-production-package-check-20261108.json`。同目录 `RE_Analyze.cmd` 直接进入诊断界面。

源码 Qt 分析窗口/后台报告测试已通过，真实 EXE 的诊断模式启动后进程保持存活。桌面 computer-use 原生管道在重试及重置后仍返回“系统找不到指定的文件”，因此本轮未完成 EXE 界面的截图/按钮点击验收，不能把存活检查当成 UI 功能或真实联机验收。
