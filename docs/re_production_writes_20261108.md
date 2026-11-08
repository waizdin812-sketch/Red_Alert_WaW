# 2026-11-08：生产指令写入、工厂代际与停止录制修正

承接用户 2ab54f2（RE分析）的工厂记录、滚动存储、房间收集和 UI 优化。整体目标仍 active：多人记录合并后追溯自然 RE 的原因。本轮没有确诊机场/AOE RE，也没有证明历史 RE 在 EXE359 中已修复。

## 可查看的结果

- 最新真实生产报告：debug/re-production-writes-final-20261108/report.html。
- 同目录 player0.zip、player1.zip，各约 2.72 MB；player0-excerpt.jsonl、player1-excerpt.jsonl 展示记录原貌；validation.json 保存完整关联结果。
- 两份 ZIP 已导入临时目录重验，通过 133 对写入、2,410 个共同 CRC 帧。验证摘要为 bundle-roundtrip-check.json 和 docs/re-production-writes-retained-revalidation-20261108.json。
- 开发版已构建：debug/re-launcher-dist-20261108-writes/StartGame/；诊断入口 RE_Analyze.cmd，必须保留整个目录及 _internal。打包验收见本页末尾。旧构建不能替代本次源码验收。

## 从状态差异推进到实际写入

新增 tools/re_production_writes.py / .js 和 tools/re_production_write_evidence.py。严格检查 EXE359 SHA256 与运行时覆盖字节；在九类已审计直线指令块前后记录字段旧值、寄存器输入、计算值、实际写入指令地址和确认值。覆盖生产进度、扣费、完成待放置、产品关联、费用初始化、暂停、恢复及取消清空。没有修改游戏数据来制造这些字段变化。

工厂构造、析构及 deleting destructor 带有本地创建序号。真实运行观察到销毁后复用同一个内存地址，新的对象具有不同创建代际；跨端不以裸指针或本地序号当共同身份。构造入口不读未初始化字段，析构返回不读已释放对象。

示例：此前 write-operands 实录在帧 241 记录到 EAX=900、EDI=16，实际 MOV 位于 0x4C9C03，生产待支付费用由 900 写为 884，两端一致。定时扣费时没有活动命令父链，所以记录 event_seq=null；工厂创建命令可通过生命周期关联，但不能把最近一次命令冒充该次扣费的直接原因。

生产记录和生命周期同时进入详细区及摘要区；普通报告新增“生产字段的实际写入与工厂生命周期”。分析仅使用首次共同 CRC 分歧前的本端记录边界。root_cause_confirmed 仍为 false。

## 真实运行与保留的失败

| 记录 | 结果及含义 |
| --- | --- |
| re-production-network-20261108-write-operands.json | 133 对写入、2,541 个共同 CRC 帧一致；此前成功的完整操作数实录，保留在 writes-live 报告目录。 |
| re-production-default-probe-20261108.json | 停止并卸载运行中探针时，两端出现 0xC0000005 at 0x00000000。不能视为日常可用。 |
| re-production-default-baseline-20261108.json | 不启用新增写入探针也出现同类退出异常，说明不能仅归因于新增写入点；具体原生崩溃根因未证明。 |
| re-production-default-retained-20261108.json | 本轮生命周期修改误把 start() 缩进到模块循环，出现 already installed；已修正并新增多模块回归。原失败记录保留。 |
| re-production-default-retained-fixed-20261108.json | 普通无命令干预双进程：CRC 0–419，共 420 帧相同；停止时保留探针，无记录错误、丢弃或原生异常。 |
| re-production-seed-retained-20261108.json | 显式种子差 1 的受控失步；双方 mismatch-frozen，257 个共同帧从帧 0 起不同，记录错误/丢弃为 0，无原生异常。不是自然 RE。 |
| re-production-writes-retained-final-20261108.json | experiment-b43f0a2c39af，实际生产/暂停/恢复/取消/再生产完成；CRC 0–2409 全同，133 对写入。原始首次验证因下述寄存器高位误报而失败，未改写原始报告。 |
| re-production-writes-retained-revalidation-20261108.json | 对同一份原始记录修正语义比较后重验及 ZIP 往返通过，无写入差异。 |

最终生产实验在停止并冻结后额外观察约 2.016 秒：两个游戏仍活着，双方 owner 仍持有探针；随后只结束实验拥有的进程，配置逐字节还原，未见原生异常。此前用户游戏 PID30856 没有被操作。

### 实测发现并修正的误报

production-ready 使用 MOV [ESI+0x70], BL，只消费 EBX 的低 8 位。两端 EBX 原值分别为 60085505、59888897，低字节都为 1，实际写入也都是 1。旧比较把完整寄存器纳入相等条件，错误报告差异。

现在跨端比较按字段宽度比较真正消费的操作数位，保留完整原始寄存器供本地复查；低字节真的不同时仍报告。回归测试包含真实观察到的这对数值，不是压掉整个操作数比较或丢弃失败证据。

## 停止、失步与失败路径

- CaptureLaunch 持有 RetainedHookOwner。录制冻结后保存记录，等待拥有的游戏退出再释放脚本/会话；保持用户的退出后附件收集和房主通知流程。
- 启动只执行一次，所有模块哈希先完成；多模块测试直接验证该顺序。
- 开始安装后即使 RPC 失败也保留 owner；JS 部分安装失败时冻结并保留已有探针，避免错误路径卸载活动跳板。
- standalone CLI 和 re_capture_worker 使用 record_until_exit：记录已冻结并保存时进程仍等待游戏退出；再次 Ctrl+C 也不会主动卸载活动探针。
- 低层 record(...retain_hooks_on_stop=False) 和专门 teardown 实验仍有旧卸载路径，仅用于开发，不是启动器当前路径。强制结束启动器/记录器、操作系统退出等边界尚未证明安全；保留探针不等于已经根治原生卸载故障。
- 新写入探针只在明确保留 owner 的路径启用。常规不额外启用伤害或对象 CRC 高开销路径。

## 覆盖边界与后续

这里只覆盖九类写入和已观察的工厂生命周期。产品对象指针跨端目前只比较空/非空，会漏掉两个不同的非空产品；产品创建/销毁、存读档、扩展代码和其他写入点尚未覆盖。定时更新的完整命令来源尚未还原。游戏输入和规则一致性也不能只由 EXE 哈希证明。

两进程使用本机 UDP，不是四台物理机。生产实验为测试脚本提交的原生命令，没有人工 UI 点击，也没有诱发生产 RE。普通分析器继续把此类测试干预标为 insufficient-evidence，不把专用验证通过当成自然根因结论。

下一步优先产品生命周期、完成放置/批量生产和未覆盖写入者，再做长局开销与多机房主收集验收；机场飞机/AOE 仍需要真实前因证据。旧 RE 包用于覆盖线索和验证，不局限于某一个记录，也不能补造过去未采集的执行过程。

## 复验入口

所有 Python、测试和构建使用 conda waw2。

    conda run -n waw2 python -m tools.report_re_production_fixture --run docs/re-production-writes-retained-final-20261108.json --output debug/re-production-writes-another-review

输出目录必须全新。隔离双进程重跑只可指向专用克隆且端口空闲：

    conda run -n waw2 python -m tools.test_re_probe_pair --workspace ../waw-re-pair-20261027-seed-restored --reuse --production --seconds 65 --ports 23234 23235 --output docs/re-production-another-run.json

不操作日常游戏目录、已有游戏进程、Git 提交/推送/重置或 rea 子模块已有改动。

## 最终回归与可执行版本验收

最终回归命令：conda run -n waw2 python -m pytest -q tests -k 're_ or multiplayer_match_room_retention'。结果 422 passed、195 deselected、9 条既有 invalid-escape 警告；日志 debug/re-production-regression-20261108-writes-verified.log。这是 RE 和相关房间用例集合，不是整个项目全部测试。

最终 PyInstaller 子进程返回码为 0，记录 debug/re-launcher-build-20261108-writes-process.json；日志同名 .log。源码、JS 与 gate 校验记录 debug/re-production-writes-package-check-20261108.json。已递归规范化源码路径后比较打包 Python code object 与最终源码编译结果，八个关键模块均一致，四个资源逐字节一致，包括生命周期保留、字节写入语义比较和原 UI 模块。

此前外层命令两次返回 1，但 PyInstaller 日志显示 COLLECT 完成；没有仅凭日志宣称成功，而是再用 Python 子进程明确取得返回码 0，并独立验证产物。打包校验曾用 marshal 字节比较，遇到集合/引用序列化导致的差别；逐代码属性比较没有语义差异，随后改用规范化 code object 相等比较，不跳过失败模块。

最终 StartGame.exe SHA256：f7acd0a40e5e7b2fd6bbf3580c56269c0a4bea63b5d6ced2feb06357a239a76e。RE_Analyze.cmd 已生成，用 --waw-re-diagnose 启动诊断页。新建测试进程 PID32712 存活 5 秒后只结束该进程，退出确认通过，记录 debug/re-production-writes-launch-check-20261108.json。没有完成可见界面截图/按钮点击验收，不能把该存活检查算作完整 GUI 或四机验收。

工作区代码和上述文档已保存；没有提交、推送或重置。goal 保持 active。下一轮从产品对象生命周期与完成放置/批量生产继续，先读本页，不重复已完成的 133 对写入和停止录制实验。
