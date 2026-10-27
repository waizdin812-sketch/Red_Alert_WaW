# 多人联机 RE 取证操作手册

目标是把偶发 RE 变成可比较、可复现的证据。SYNC 报告是结束时的状态快照，单独使用通常无法还原第一个出错指令；因此先固定每个客户端的输入，再通过调试器捕获运行中最早的状态差异。

## 每次 RE 后：保全四方材料

如果希望减少手工操作，可以在游戏启动前为每台机器启动轻量观察器。它只轮询 `SYNC*.TXT` 并复制新文件，同时记录可见的 `gamemd.exe`/Syringe 进程信息，不注入进程也不改变游戏：

```powershell
conda run -n waw2 python tools/watch_sync_case.py `
  --root "D:\Games\RedAlert" `
  --output "D:\RE-cases\2026-10-27-map-or-match-id\client0" `
  --label client0
```

RE 后按 `Ctrl+C` 停止；随后检查 `watch-manifest.json` 和 `sync/`。每名玩家使用各自的新输出目录；不要对同一目录同时运行观察器和手动采集器。观察器是证据保全工具，不能从弹窗本身判断原因。

建立如下事件目录，客户端目录不要混放：

```text
cases/2026-10-27-map-or-match-id/
  client0/
  client1/
  client2/
  client3/
```

在每位玩家的游戏根目录分别运行（将输出路径换成该玩家可写的事件目录）：

```powershell
conda run -n waw2 python tools/collect_re_case.py `
  --root "D:\Games\RedAlert" `
  --output "D:\RE-cases\2026-10-27-map-or-match-id\client0" `
  --label client0 `
  --sync-dir "D:\Games\RedAlert"
```

如果 SYNC 文件已被手工放到其他位置，明确指定文件：

```powershell
conda run -n waw2 python tools/collect_re_case.py `
  --root "D:\Games\RedAlert" `
  --output "D:\RE-cases\2026-10-27-map-or-match-id\client0" `
  --label client0 `
  --sync "D:\Temp\SYNC0.TXT"
```

采集默认会复制常见 EXE/DLL/MIX/配置；对每台机器都应检查 `manifest.json` 是否实际包含本局地图、规则文件、spawn 配置、启动参数和相关插件。缺少的文件通过 `--include <root-relative-path>` 重复添加。收集后不要编辑原始 SYNC 和动态日志；分析输出另存。

## 汇总静态快照

从包含四个客户端目录的事件根目录运行：

```powershell
conda run -n waw2 python tools/diagnose_re_cases.py `
  "D:\RE-cases\2026-10-27-map-or-match-id" `
  --output "D:\RE-cases\2026-10-27-map-or-match-id\analysis.json"
```

重点检查顶层 `summary` 中反复出现的区段和文件差异频次，再看 `artifact_hashes`、`metadata_differences` 和 `section_difference_clues`。哈希记录按客户端归并；缺少客户端或同客户端多版本时会单独标出，只有各客户端都有唯一哈希且不同才可确认文件不一致。每区段只展示排序后的首个身份差异，身份顺序不是时间顺序。报告行身份对齐是启发式的，SYNC 只记录终局状态，报告中出现的“优先客户端”不等于首先发生错误的客户端。多个事件根目录可同时传给聚合器，summary 会跨事件统计重复线索。

需要查看完整 SYNC 比较细节时，也可直接执行：

```powershell
conda run -n waw2 python tools/analyze_sync.py `
  "D:\RE-cases\2026-10-27-map-or-match-id\client0\SYNC0.TXT" `
  "D:\RE-cases\2026-10-27-map-or-match-id\client1\SYNC1.TXT" `
  "D:\RE-cases\2026-10-27-map-or-match-id\client2\SYNC2.TXT" `
  "D:\RE-cases\2026-10-27-map-or-match-id\client3\SYNC3.TXT" `
  --json "D:\RE-cases\2026-10-27-map-or-match-id\sync-comparison.json"
```

## 复现时：动态定位分歧边界

每个客户端使用同一份目标 `gamemd.exe` 和对应 x32dbg 配置，依据 [x32dbg_sync_logging.md](x32dbg_sync_logging.md) 对候选 RE/CRC 路径采集 JSONL。每次命中至少记录：

- 实际游戏帧（读游戏状态，不能用断点命中次数代替）和断点地址；
- 相关全局变量/比较操作数、通用寄存器和必要的栈内存；
- 返回地址、完整调用栈、进程模块基址及 EXE 哈希；
- 命中是否进入 SYNC/RE 报告分支，事件发生前后附近的命令/随机状态线索。

四份日志分别保存后运行：

```powershell
conda run -n waw2 python tools/compare_sync_debug_logs.py `
  client0.jsonl client1.jsonl client2.jsonl client3.jsonl `
  --output debug-diff.json
```

比较器会给出同一帧、同一地址的字段差异，也会列出只有部分客户端记录到的断点命中；先核对输出中的帧范围和断点地址集合，排除日志覆盖不同或断点配置不一致。随后沿调用栈和对象/命令状态追到负责写入该字段的函数；在完全相同的客户端文件和设置下重复比赛。每轮只改变一个候选输入，观察首个差异是否随之出现/消失。只有这条链条可以重复，才把它记为根因。

## 本仓库样本与静态逆向锚点

- 当前根目录 `SYNC0.TXT`–`SYNC3.TXT` 的帧/网络元数据相符，但 Aircraft、Anim 等多类 CRC 有差异，而且客户端离群点不唯一。它证明存在状态差异，不足以判断原因。
- `docs/gamemd_sync_reverse_evidence.md` 记录 Ghidra 静态证据和置信边界；当前二进制 SHA-256 为 `0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`，基址 `0x00400000`。
- SYNC 写出函数候选为 `0x0064DEA0`、`0x006516F0`；格式串有效指令点为 `0x0064DEC4`、`0x00651716`。
- 实际 Framesync CRC 失配检查已定位到 `0x0064C6F0`，比较本地帧 CRC 与 type `0x1C` 帧事件携带 CRC；断点字段与版本限制见 `docs/x32dbg_sync_logging.md`。`0x0064CCF2` 是通知结果点。旧候选 `0x00698A2D/0x00698C35` 为配置解析路径，已从计划移除。

目前没有四方实时调试日志或该事件的独立文件 manifest，因而具体样本根因仍待下一次可复现事件取证。
