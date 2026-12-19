# Fuck_RE 帧历史记录器

用仓库的 Syringe 和游戏根目录的 `Fuck_RE.dll` 启动对局即可。记录器默认覆盖全部报告对象，每 4 个逻辑帧采集一次并写入进程内存。发生同步错误（RE）或在对局窗口按 **Ctrl+L** 时，记录器仍会立即采集触发帧，并把历史追加到游戏根目录的 `DEBUG.txt`。游戏仍会生成原生 SYNC 文件。常规历史的时间分辨率为 4 帧，触发快照不受采样间隔影响。

## 查看日志和比较玩家

每位玩家保留自己的完整 `DEBUG.txt` 即可。文件中的 `HISTORY_BEGIN schema=3` 标出一次导出的原因、触发帧和历史范围。后面的块已经在采样时无损压缩。详细报告在对局结束后展开。

在 Windows 的命令提示符中，从游戏目录执行以下命令可生成可读日志。输出文件请使用新名字。

```bat
tools\fuck_re\expand_history.exe DEBUG.txt > expanded.txt
```

也可在 Windows 或 Linux 上使用 Python。Windows 使用随附的离线阅读器，Linux 首次运行自动用 C++17 编译器构建阅读器。阅读器和压缩库均可离线使用。

```sh
python tools/fuck_re/expand_history.py DEBUG.txt --output expanded.txt
python tools/fuck_re/compare_players.py 玩家A/DEBUG.txt 玩家B/DEBUG.txt
python tools/fuck_re/compare_players.py 玩家A/DEBUG.txt 玩家B/DEBUG.txt 玩家C/DEBUG.txt --trigger 96
```

比较时请选择**同一场对局**。工具默认选择每个玩家最后一次完整的 SYNC 导出，只有手动导出时选择最后一次手动记录。它逐对比较共有的完整逻辑帧，另外核对相同帧、相同 SYNC 入口的触发快照。各端地址在各自日志内解析，跨端比较使用对象 UID、类型、数组顺序、累计 CRC、RNG、全局同步环和地图层。输出给出每类首个可见分歧，另列命中单位的具体字段，包括生命值、位置、任务和目标。历史窗口可能从分歧发生后才开始。退出码 0 表示所比字段一致，1 表示有差异，2 表示无法完成对照。

在展开后的文本中搜索 `[Fuck_RE] behavior` 加单位类型或 `uid` 可读连续动作；`snapshot` 是逐帧单位明细，`relation=locked_by` 可反查谁锁定了目标。用 `verification complete_crc_consecutive=`、`missing_cumulative_crc`、`render_errors` 和每帧的 `issues` 查看覆盖情况。

## 采集内容

- 共 55 组有序清单，包括原生 SYNC 的 43 类累计校验、五个地图层和逻辑层。对每个唯一对象保存固定版本识别出的实例字节。同步参与对象及类型涵盖单位、步兵、飞机、建筑、House、队伍、工厂、弹体、动画、武器、弹头、粒子和触发器等。
- 四类单位的完整校验包含 Object、Mission、Radio、Techno、适用的 Foot 及具体类字段。保留双精度浮点的原始八字节、计时器、Radio 槽、两组目标引用及平行的威胁值。步兵类型额外保留外部序列表。导出后在离线阅读器中从归档重建 CRC，普通采样只读游戏状态。
- 每帧另有玩家及颜色、任务和目标坐标、当前身体和炮塔朝向、车辆运动状态、地图层校验、256 个全局 CRC 槽、随机数发生器状态、会话参数和可用的网络记录。RE 入口另保存 offending event。启用游戏自带的 `-MPDEBUG` 时，还保存已填充的原生历史槽，包括其外部单位和层记录。
- 环形缓存让多帧共享一个 LZ4 压缩基准，每帧独立保存相对该基准的无损 XOR 差分。布局变化导致差分变大时建立新基准。基准和差分在采样时就准备好可写入 DEBUG 的 Base64 块，触发时直接追加现成块和独立采样的触发状态。64 MiB 是历史存储的软预算，保留 30 个已采集帧优先。进程还使用读缓冲和解码临时内存。遇到未知 vtable、不可读数据或内存不足时，报告会标出实际缺项。`stored` 仅统计历史有效载荷，不含当前基准的原始工作副本、采集缓冲及容器开销。每帧的 `capture_us` 包含采集、压缩及淘汰耗时，`read_us` 是其中的采集部分。

## 离线解码与同帧对照

从仓库根目录执行。JSON 会按帧写出，完整原始字节会占用较多磁盘空间。输出路径应为新文件。

```sh
python tools/fuck_re/decode_history.py DEBUG.txt --output decoded-history.json
python tools/fuck_re/compare_sync.py DEBUG.txt SYNC0.TXT
python tools/fuck_re/compare_sync.py DEBUG.txt SYNC0_080.TXT
python tools/fuck_re/compare_sync.py DEBUG.txt --history-slots 单个客户端的原生历史槽目录
```

前两种对照读取同一次 RE 的触发快照。最后一种用普通历史帧逐一对照该客户端同一次导出的原生历史槽。这些入口同时支持旧版文本与新版紧凑文件。用于人工检索的行为和 CRC 在展开后的文本中。

## 针对的游戏版本与构建

当前目标是仓库内的 **NPatch Special Edition 2.0 #5901**，`gamemd.exe` 的 SHA-256 为 `6106557fab93c9be51e8d160a76d09be0befaa2c929e23ef94f81232b062fdc5`。生成器校验完整哈希，Syringe 握手校验 EXE 大小、时间戳、CRC32 和四个 hook。x86 构建命令如下。

```sh
python tools/fuck_re/verify_target.py
python tools/fuck_re/build.py --compiler <32位Windows交叉C++编译器> --deploy
python -m pytest -q tests/test_fuck_re_*
```

实测环境、双端同帧结果、历史深度、采集耗时和原生报告样本路径记录在[验证日志](COVERAGE.md)。`test_game_sync.cpp` 是用于本地验收的独立 Syringe 模块。

压缩器静态链接了 LZ4 1.9.4，许可见 [LZ4 二条款 BSD 许可](vendor/lz4/LICENSE)。游戏机无需安装额外的压缩库。
