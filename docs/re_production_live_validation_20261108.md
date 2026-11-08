# 2026-11-08：真实双进程生产链验证

后续已增加 [实际指令写入、工厂代际与停止录制验证](re_production_writes_20261108.md)。最新报告位于 debug/re-production-writes-final-20261108/：133 对写入、2,410 个共同 CRC 帧一致；本页的 chain 构建及较早覆盖边界保留作历史记录。

本记录覆盖此前“真实双端生产尚未完成”的状态。基线仍是用户提交 2ab54f2，保留生产探针、滚动存储、房间收集与 UI 优化。通用 RE 根因诊断目标仍 active；本轮没有确诊自然 RE。

## 可查看的产物

- 可读报告：debug/re-production-live-20261108/report.html。
- 两份真实录制：同目录 player0.zip、player1.zip，每份约 2.67 MB，含完整事件、探针源码与配置、manifest。
- 同目录 player0-excerpt.jsonl、player1-excerpt.jsonl 是生产相关摘录；validation.json 是验证结果；sources.json 保留来源与 ZIP 哈希。
- 新目录式启动器：debug/re-launcher-dist-20261108-chain/StartGame/StartGame.exe；同目录 RE_Analyze.cmd 以 --waw-re-diagnose 打开诊断页，需保留整个目录及 _internal。打包验收见本文件末尾。
- 真实种子失步示例仍是 debug/re-seed-demo-20261031-v6/player0.zip、player1.zip；本轮生产示例是正常同步验证，不冒充 RE。

## 实验结果

隔离工作区 ../waw-re-pair-20261027-seed-restored，运行 experiment-0f7653c27f53。两个实际 EXE359 进程经本机 UDP 通信；仅发送端通过原生事件构造器与已审计的出站队列语义提交测试命令，观察端不发命令。没有直接改工厂或产品状态；不是 UI 点击，也不是两台物理机器。

| 阶段 | 两端执行帧 | 观测 |
| --- | ---: | --- |
| 展开基地车 | 72 | 后续观察到 GACNST |
| 生产 GAPOWR | 232 | DemandProduction 返回真，创建候选产品，待支付费用 900 |
| 暂停 | 276 | Suspend 返回真，suspended 从 0 到 1 |
| 恢复 | 300 | Unsuspend 返回真，suspended 从 1 到 0 |
| 取消 | 336 | AbandonProduction 返回真，产品清空、待支付费用归零 |
| 再次生产 | 396 | 新候选工厂/产品 ID，DemandProduction 返回真 |
| 已完成待放置 | 首次采样 900 | GAPOWR，progress=54、balance=0、suspended=1 |

共同 CRC 连续覆盖 0–2405，共 2,406 帧，全部相同；各有 10 对生产函数入口/返回，记录错误与丢弃为 0。实验进程全部结束，克隆配置全部还原，无注入器异常。旧 SYNC0/1 均标记 unchanged-preexisting；本轮没有新的失步报告。未执行建筑放置、单位批量生产、长局或四物理机验证。

先前失败实验已保留。预置 AMCV 与自然开局 AMCV 相邻时，展开事件执行但没有基地。移除预置单位、只使用唯一自然 AMCV 后成功；这是测试场景修正，不是历史 RE 修复。某轮部署额外挂钩在 0x4C76C4 检测到加载字节不符后拒绝，未放宽校验或覆盖已有补丁。

## 本次代码

1. tools/re_production_fixture.py / .js：仅用于显式 --production 双端隔离实验；精确 EXE 哈希及加载字节校验；在逻辑线程提交展开/生产/暂停/恢复/取消请求，每 30 帧观察工厂。正常录制不启用测试代码。
2. tools/validate_re_production_fixture.py：校验双方身份、源码哈希、事件/函数配对、实际状态效果、产品类型、完成待放置、CRC 连续性、进程清理及输入还原。返回缺失、CRC 重复/缺口、模块差异、错误产品和虚假成功均拒绝。
3. tools/re_production_evidence.py：实测发现同一个取消命令会从 gamemd.exe+0xFABAB 与 +0xCA7EF 两处调用 AbandonProduction。仅当所有端的调用位置集合相同且各自唯一时细化配对；同位置重复或集合不同仍无法唯一对齐，不按行号或结果值硬配。
4. tools/report_re_production_fixture.py：生成中文专用实验报告、双方 ZIP、摘录及来源清单。普通 RE 分析器仍拒绝将 test_intervention 当作自然 RE 证据。
5. tools/test_re_probe_pair.py：新增 --production，记录启动前 SYNC 基线，区分复用目录里的旧报告。

原始 docs/re-production-network-20261108-verified-chain.json 保留运行时首次验收失败（同方法两次调用导致配对歧义）。修正调用位置配对后对原始捕获重验通过，见 docs/re-production-network-20261108-chain-revalidation.json 和可读报告旁 validation.json。没有改原始事件。

## 复验

在项目根目录使用 waw2，新输出目录不能已存在：

    conda run -n waw2 python -m tools.report_re_production_fixture --run docs/re-production-network-20261108-verified-chain.json --output debug/re-production-live-recheck

重新实验使用已存在且无游戏进程的隔离克隆，端口需空闲，不能指向日常游戏目录：

    conda run -n waw2 python -m tools.test_re_probe_pair --workspace ../waw-re-pair-20261027-seed-restored --reuse --production --seconds 65 --ports 23208 23209 --output docs/re-production-new-run.json

## 剩余工作

现在能复核命令、两端执行、函数边界与状态变化，仍不能证明内部哪条写入首先引发自然 RE。优先增加生产字段写入、对象创建/销毁代际，再验证放置和批量生产；之后扩展多机收集、长局开销与机场/AOE 场景。当前完整生产测试不是历史 RE 根因确诊。

## 测试与打包记录

扩大回归：400 passed、195 deselected、9 条既有 invalid-escape 警告（日志 debug/re-production-regression-20261108-chain.log）。随后增加报告 HTML 转义测试与空调用位置防护，最终定向测试 40 passed：生产证据、实验脚本、严格验证器、普通报告与房间收集。所有 Python 和测试均通过 conda waw2。JavaScript 模拟回调覆盖观察端不写队列、队列满/非法指针范围拒绝、尾部回绕、精确事件参数、重复 MCV 和冻结保护。

新版目录式启动器构建成功，EXE SHA256：e985d4e0e5cbc1a83e908a6ebe996f56ff3f0d52b8787d8769c23cfcf85e4889。已检查封包包含生产解释模块与调用位置细分、原生产探针、滚动存储、诊断 UI；JS、gate DLL 和两份种子实录资源逐字节匹配源文件。检查清单：debug/re-production-chain-package-check-20261108.json。

诊断模式启动后 5 秒仍存活，随后仅结束本次启动的测试进程 PID31408。记录：debug/re-production-chain-launch-check-20261108.json。这只是启动存活检查，没有完成可见窗口截图和按钮点击验收；不得把它当成完整 GUI 验收。此前已有用户游戏 PID30856 未由本次实验操作。

本轮没有提交、推送、重置 Git，也没有修复或覆盖 rea 子模块的已有修改。继续保留失败运行、原始证据与后验验证结果，后续从本页和真实双端捕获继续。

最终还将生成的两份 ZIP 导入新的临时目录，从导入结果重新运行严格验证，通过且共同帧仍为 2,406；普通分析器保持 insufficient-evidence（测试干预排除）。见 debug/re-production-live-20261108/bundle-roundtrip-check.json。这确认报告旁的 ZIP 自身可导入和验证，不只是源目录能通过。
