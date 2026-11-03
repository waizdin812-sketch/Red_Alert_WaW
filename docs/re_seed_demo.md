# 双端 Seed 分叉演示

这是 2026-10-31 重新运行的 EXE359 双进程联机受控实验，不是伪造的日志：两个 `gamemd.exe` 通过本机 loopback 互联，记录器从进程启动前挂接。实验只把 client1 的 `Settings.Seed` 从 `585333145` 改为 `585333146`，其他受控配置相同；不是自然发生的历史 RE，也不是机场/AOE 场景。两端都捕获到网络 mismatch 事件并生成 SYNC 文件；这次没有保存 RE 弹窗截图，因此“出现弹窗”不能作为已验证结论。

## 可直接查看的产物

重新打包与房主汇总产物位于 `debug/re-seed-demo-20261031-v6/`；双进程运行摘要为 `debug/re-seed-demo-live-run.json`：

- `player0.zip`、`player1.zip`：两名玩家各自的完整便携记录包，含 `manifest.json`、`events.jsonl` 及采集到的 `spawn.ini`、`spawnmap.ini`、SYNC 等附属文件。
- `record-excerpts.json`：从原始 events 中抽出的初始化、状态复制、首次随机数、首帧 CRC 和 mismatch 记录；250 项随机表以 SHA-256 和前四项展示，完整表仍在 ZIP 内。
- `host-report/report.html`：房主导入两个 ZIP 后生成的可读报告。
- `host-report/analysis.json`：机器可读的完整分析数据。
- `demo-summary.json`：演示范围、分叉帧、seed 边界和限制摘要。

两端原始采集目录保留在：

    D:\wenjian\moxing\qt5\waw-re-pair-20261027-seed1\client0\capture-925b9ebef066
    D:\wenjian\moxing\qt5\waw-re-pair-20261027-seed1\client1\capture-925b9ebef066

以下值摘自本次两端 `events.jsonl`，完整事件见各自 ZIP 内的 `clients/clientN/events.jsonl`：

| 玩家 | 初始化函数收到的 seed | frame 0 CRC | mismatch 记录帧 |
| --- | ---: | ---: | ---: |
| client0 | 585333145 | 3592281186 | 256 |
| client1 | 585333146 | 3428538072 | 256 |

单端事件按 `seq` 排序，关键链条为 `rng-init-before`（记录输入 seed）→ `rng-init-after`（250 项状态表）→ `rng-copy-before/after`（状态复制及写后确认）→ `rng-state`（首次使用前状态）→ `crc` → `mismatch`。`record-excerpts.json` 保留这些事件的帧号、序号、调用来源和表摘要，完整 250 项表在原始事件中。

## 分析过程

1. 校验每端 `manifest.json` 的对局 ID、玩家 ID、EXE SHA、记录状态、丢记录数和探针错误数。此演示两端对局 ID/EXE SHA 一致，均从 frame 0 开始，状态为 mismatch-frozen，`dropped=0`、`probe_errors=0`。
2. 比较共同帧 CRC。首个分叉在 frame 0；到 frame 256 收到 type 28 SYNC mismatch，delay 12，对应检查源帧 244。两端共观察到 257 个共同 CRC 帧，全部不相同。
3. 比较每端首次 RNG 使用前的 `rng-init-before/after`、`rng-copy-before/after` 与 `rng-state` 事件。初始化函数 `gamemd.exe+0x65C6D0` 的实参分别为 `585333145` 和 `585333146`；依据 EXE359 原机器码重算后，各自 250 项状态表均逐项吻合。复制到首次使用状态的写入也已确认。保留的两份 `spawn.ini` 中 `[Settings] Seed` 与实参分别一致，清单哈希吻合，文件修改时间早于进程创建；配置文件是事后复制，不能单独证明游戏读取了该字节内容。
4. 因为种子是实验里唯一改变的配置，并且 seed 输入差异解释了完整 RNG 初态差异，所以这个受控实验的分叉原因是 seed 输入不一致。恢复对照中两端 seed 相同，713 个共同 CRC 帧全部相同。

报告中通用字段 `root_cause_confirmed=false` 仍保持保守值：它表示未确诊一般历史事故；这不抹掉本受控实验的已知人为干预和 seed→RNG 初态证据。该演示没有证明普通多人 RE 是随机 seed 不同造成的。

## 重新生成 ZIP 和房主报告

直接查看：在仓库根目录运行 `conda run -n waw2 python WAWlauncher.py`，点击侧栏“RE 记录分析”→“载入 Seed 分叉演示”→“分析本局 RE”→“打开诊断报告”。也可运行 `RE_Diagnose_GUI.cmd` 打开独立诊断窗口。上述入口需要本仓库的演示 ZIP；尚未制作包含演示数据的冻结版启动器 EXE。

报告首页会显示首个共同 CRC 分叉帧、两端初始化 seed、与 EXE359 初始化指令吻合的 RNG 状态证据，以及来源哈希。`record-excerpts.json` 展示两份记录的关键原始事件，便于逐步核对报告结论。

在仓库根目录执行：

    conda run -n waw2 python -m tools.re_seed_demo --output debug/re-seed-demo-new D:\wenjian\moxing\qt5\waw-re-pair-20261027-seed1\client0\capture-925b9ebef066 D:\wenjian\moxing\qt5\waw-re-pair-20261027-seed1\client1\capture-925b9ebef066

这个命令重新校验原始记录、分别生成两名玩家 ZIP、模拟房主导入并运行离线分析。要重新启动两份游戏再制造一次可控 seed 分叉，可用 `conda run -n waw2 python -m tools.test_re_probe_pair --source <EXE359 游戏目录> --workspace <全新的隔离目录> --seconds 40 --ports 23196 23197 --seed-delta 1 --output <运行摘要 JSON>`；需要两个可用 UDP 端口，不能把 workspace 指向玩家日常游戏安装目录。

此演示证明了双端采集、便携包、房主汇总和一种已知原因的分析链可工作。距离目标还缺真实四台机器的自动传包、低开销生产采集，以及对对象状态/命令/调用路径的更广覆盖。一般 RE 的根因确诊仍需每个具体案例的证据和受控验证。
