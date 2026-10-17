# 联机诊断 GUI

在 Windows 游戏目录中运行 `WAW-Multiplayer-Diagnostic.exe`。每次点击启动都会在游戏目录下创建独立目录：

```text
multiplayer-diagnostics/YYYYMMDD-HHMMSS-run2/
multiplayer-diagnostics/YYYYMMDD-HHMMSS-syringe/
```

目录中的 `events.jsonl` 是逐行 JSON 日志。它包含：

- 启动模式、实际命令、进程号和游戏目录；
- `gamemd.exe`、`CnCNet-Spawner-NP2.dll`、MIX、INI、MAP、批处理文件的大小和 SHA256；
- `ipconfig`、`route print -4`、`netstat -ano -p udp` 的输出；
- Windows `netsh trace` 生成的 `network.etl`（若权限或系统不支持，会在 JSONL 中记录失败原因）；
- Syringe 模式实际写入的 `spawn.ini`、`spawnmap.ini` 内容和 SHA256；
- 游戏进程发现、模块加载、NP2 DLL SHA256、GameID、网络头、XOR key、端点表、来源端口策略；
- Syringe 启动后 NP2 DLL 是否实际注入；未注入会记录 `np2_missing`，避免把普通 gamemd 进程误当作注入成功；
- CRC 基线稳定性、代码块 mismatch、完整性检查 Hook 字节、帧号和退出码；
- 监测错误、启动失败和结束时间。
- 游戏结束后查询最近的 Windows Application Error 事件，记录故障模块、异常码和退出原因；非 Windows 环境会明确记录不可用。
- `diagnostic_hypotheses` 会把本项目逆向分析对应的检查目标写入日志，便于后续报告知道每个字段用于排查哪类故障。

原版 `run2.bat` 通常没有 `CnCNet-Spawner-NP2.dll`。这时日志会写入 `attached_basic` 和 `process_poll`，仍会记录 EXE、模块列表、网络端口和 ETL；Syringe 模式则额外写入 NP2 的运行时采样字段。

两名玩家各运行一份工具。原版对照选择“run2.bat 原版启动”；测试注入路径选择“Syringe SPAWN 启动”。Syringe 模式需要填写双方玩家名、n2n 虚拟 IP、选择地图、选择国家、填写 AI 数量和相同的本局 GameID，并且只让一方勾选“我是房主”。双方必须互填对方玩家名；工具会按固定的 host-first 顺序生成双方共享 House 编号，避免客户端视角把颜色、国家和出生点重新排序。选择游戏目录后地图下拉框会自动扫描根目录和 `maps\\` 目录，也会扫描根目录的 MIX。工具复用了项目的 Westwood Blowfish 解密实现，因此支持加密 MIX；普通 MIX 使用标准库快速读取，加密 MIX 仅在需要时延迟加载解密器。MIX 无法反向还原任意哈希文件名时，可在地图名框手工输入完整条目名（例如 `all01t.map`）。日志会记录 MIX SHA256、条目哈希、条目大小和解包后地图 SHA256。工具要求所选地图包含 `[Waypoints]`，并会在写入前把已有的 `spawn.ini`/`spawnmap.ini` 备份到本局日志目录；地图文件会复制为新的 `spawnmap.ini`，避免沿用旧地图。游戏目录中的 `spawn.ini` 和 `spawnmap.ini` 会被写入。

需要打包时，在 Windows 的游戏仓库根目录执行 `tools\\build_multiplayer_diagnostic.bat`。它需要 PyInstaller：

```bat
py -m pip install pyinstaller
tools\\build_multiplayer_diagnostic.bat
```

`events.jsonl` 是取证记录，不是修复工具。它记录进程的实际状态和运行时数据，不能保证一次日志就能定位所有可能的规则、资源或驱动问题；双方同一局的日志必须配对分析。

拿到两局日志后，可以用报告脚本先比较关键差异：

```bat
py tools\multiplayer_diagnostic_report.py baseline\events.jsonl syringe\events.jsonl
```

需要机器可读结果时加 `--json`。报告会特别标出 NP2 是否存在、版本哈希、GameID、网络头、XOR key、spawn 文件哈希、代码 CRC mismatch 和进程退出码；原始 `events.jsonl` 与 `network.etl` 仍应作为最终证据保留。
