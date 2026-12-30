# Red_Alert_WaW · 项目工作约定

适用于本项目及所有子目录。开始工作先阅读用户当前要求、对应模块的 README 和 `docs/` 中相关记录，沿用已有工程结构、构建入口与验证方式。

## 代码机与目标机

### 判断当前机器（开始工作前先执行）

按以下顺序判断，不凭主机名、路径或历史记录推断：

1. **当前机器是 Windows：直接判定为目标机，无需检测 GPU。**
2. 其他系统以有无 GPU 为准：**有 GPU 为目标机，没有 GPU 为代码机。**

非 Windows 机器执行以下检测：

```bash
if nvidia-smi -L 2>/dev/null | grep -q '^GPU ' || ls /dev/nvidia[0-9]* >/dev/null 2>&1; then
  echo "目标机"
else
  echo "代码机"
fi
```

- 该检测为只读轻量命令，允许在代码机执行，不受下方“环境探测”限制。每次新会话或更换机器后重新判断。
- 判定为代码机时，遵守下方全部代码机限制；判定为目标机时，代码机限制不适用，临时目录、资源占用和任务安全等其余约定仍须遵守。

### 职责划分

- **代码机只允许轻量的文本阅读、代码和文档编辑、共享队列提交、低频查询状态和已有结果。所有 CPU、GPU 和批量存储工作均交给用户指定的目标机。即使是小测试、语法检查或验证脚本，也须在目标机运行。**
- 环境探测、依赖安装、编译、单元测试、集成测试、批量搜索与统计、反汇编、二进制解析与校验、资源处理、图像和视频处理、游戏运行、打包以及批量复制均通过目标机执行。代码机不启动 worker，不因本机缺少工具或依赖而修改目标机已经验证的配置。
- 使用共享目录和既有 worker 控制目标机，不假定可以 SSH。目标机不可用时继续可独立完成的代码和文档工作，保留待执行命令和验证项，待目标机恢复后再执行。
- Linux H20 目标机承担适合 Linux 环境的 CPU/GPU 工作。Windows 专属的 MSVC、PyInstaller Windows EXE 打包、原生 DLL 加载和游戏实际运行等，使用用户指定且核实过的 Windows 目标环境；历史 Windows 命令及 `waw2` Conda 环境参考对应模块文档，实际可用性须核实。

## 临时目录（强制）

- **代码机和所有目标机均禁止向 `/tmp` 或其子目录写入任何内容。** 包括小测试、脚本、日志、缓存、锁、套接字、编译中间文件、解包目录、截图、渲染帧和工具默认生成的文件；也禁止通过软链接或其他方式间接写入 `/tmp`。
- 代码机临时根为 `/data/codex-tmp`。H20 目标机沿用 `/data/home/cchaocchen/codex-tmp`，使用前在目标机核实可写性。每次执行使用该机器临时根下独立的 `red_alert_waw/<任务标识>` 子目录，避免覆盖并发任务。临时路径不可用时，改用用户认可的可写目录，严禁回退到 `/tmp`。
- 启动命令及其子进程均须设置 `TMPDIR`、`TMP`、`TEMP`，按需要显式设置工具自身的缓存、构建、测试和运行时目录，例如 pytest `--basetemp`、PyInstaller `--workpath`、编译器临时目录、Qt/XDG 运行目录以及 Wine/X11/Blender 的临时文件和套接字位置。若工具不能避开 `/tmp`，先改用能够满足约定的执行方式。Windows 目标机同样设置 `TEMP` 和 `TMP` 至已核实的独立任务目录。
- Python 轻量客户端使用 `python3 -B` 或 `PYTHONDONTWRITEBYTECODE=1`。缓存和可重新生成的临时产物留在指定任务目录，正式代码、说明、验收记录和交付物放在共享项目的对应目录。两台机器即使具有相同绝对路径，也须确认该路径是否共享。
- 只清理本次任务创建、已确认可再生且无运行任务引用的临时文件。保留其他任务的缓存、日志和产物。

## 远端入口与机器核实

| 用途 | 路径 |
|---|---|
| 共享项目根目录 | `/mnt/gyfs_llm/cchaocchen/Inpaint-Anything/Red_Alert_WaW` |
| 双队列工具 | `/mnt/gyfs_llm/cchaocchen/gpu_cpu_worker` |
| 已有 H20 运行根 | `/mnt/gyfs_llm/cchaocchen/worker_runs/lyra_h20_01` |
| CPU 队列 | `/mnt/gyfs_llm/cchaocchen/worker_runs/lyra_h20_01/cpu/queue` |
| GPU 队列 | `/mnt/gyfs_llm/cchaocchen/worker_runs/lyra_h20_01/gpu/queue` |
| 代码机临时根 | `/data/codex-tmp` |
| H20 目标机临时根 | `/data/home/cchaocchen/codex-tmp` |

上述 H20 队列是原参考项目已部署的共享执行入口，2026-12-22 已读取到两条队列的近期在线心跳。先读双队列工具的 `README.md` 和 `AGENTS.md`，按用户指定机器和资源提交，并核实本项目实际可见性与运行环境。历史记录中的解释器为 `/data/miniconda3/envs/env-3.11.9/bin/python3`，须按本次任务和目标机实际配置核实。其他机器使用独立运行根，不擅自切换目标或使用其他用户的队列。

### 每次提交前

1. 只读检查运行根中的 `node.json`、`last_launch.json`，核对主机、完整 GPU UUID 集合、boot ID 和 worker 解释器，确认目标机与当前代码机为不同执行机器。机器或 GPU 集合更换时重新核实身份，并使用独立运行根。
2. 间隔数秒读取两次 CPU/GPU 的 `queue/worker-status.json`，确认同一 PID、主机及解释器匹配、状态在线、`updated_at` 递增且足够新。主机名或静态 online 字段不足以证明存活。检查运行中及排队的任务，修改共享脚本前核对其依赖关系。
3. 确认队列目录已存在后才调用 `control.py`，因为即使 `list` 也可能创建目录。代码机只执行轻量查询，使用项目根作为工作目录。
4. 通过 CPU 队列在目标机预检实际 boot ID、共享项目路径的可见性及读写权限、任务解释器、依赖、临时目录、磁盘、内存、负载和必要的 GPU 资源。明确本次可使用的资源，避免干扰现有进程。正常 worker 直接复用，异常时先核实原因。
5. CPU、编译、测试及存储任务使用 CPU 队列，其默认屏蔽 CUDA。GPU 任务使用 GPU 队列，显式设置获准的完整 GPU UUID。两条队列分别串行、彼此可并行并共享机器资源。跨队列依赖须先确认上游产物就绪。

代码机查询示例，在核实运行根后执行：

```bash
export TMPDIR=/data/codex-tmp
export TMP="$TMPDIR" TEMP="$TMPDIR" PYTHONDONTWRITEBYTECODE=1
P=/mnt/gyfs_llm/cchaocchen/gpu_cpu_worker
R=/mnt/gyfs_llm/cchaocchen/worker_runs/lyra_h20_01
python3 -B "$P/control.py" --queue "$R/cpu/queue" list
python3 -B "$P/control.py" --queue "$R/gpu/queue" list
```

提交时使用 `python3 -B "$P/control.py" --queue "$QUEUE" submit --cwd "$PROJECT" -- ...`，显式指定本项目绝对路径、目标机解释器或启动脚本。任务启动脚本首先为本次任务创建目标机临时目录并设置环境变量，核实 boot ID 后执行实际工作。命令保持前台运行，Shell 使用 `set -euo pipefail`。输出路径按本次任务独立设置，避免依赖旧任务的绝对路径、历史 PID 或过期的运行状态。

### 监控和故障处理

- 保存队列、任务 ID 和提交时间。通过 `status TASK_ID` 或 `logs TASK_ID` 查询，后者只显示末尾 64 KiB。完整日志位于 `$QUEUE/runs/$TASK_ID/train.log`，对应状态文件为 `status.json`，服务日志为 `$R/cpu/worker.log` 与 `$R/gpu/worker.log`。
- 区分排队、实际运行、成功退出、产物校验及功能验收。按合理间隔查询直至完成。共享盘暂时读取失败时稍后重读，避免重复提交。
- 任务失败先看完整日志，核对进程、子进程、锁和已经生成的文件，保留原任务证据。不得删除 worker 锁、硬件绑定、队列记录或日志来绕过检查。仅在用户授权范围内停止明确的任务 ID，不停止无关作业。
- `retry` 会重新执行原命令。变更参数、补做部分流程或恢复任务时，先核对已有产物和实际恢复入口，再使用独立输出路径和新任务记录。

## 项目代码、构建和交付

- `WAWlauncher.py` 与 `launcher_lib/` 为启动器及其实现，`NP2_compiler/` 为补丁编译器，`Ares/` 为相关组件源码，`tests/` 和各模块自身的测试目录维护测试。编辑前阅读对应模块已有说明，优先复用既有构建和测试入口。
- `docs/TODO/`、`docs/IE/`、`docs/RE/`、`docs/log/` 等已有目录用于相关任务、异常、逆向记录和运行证据。沿用项目的文档组织方式，新增重要任务记录应包含目标、代码版本、实际命令和环境、输入、输出、队列与任务 ID、提交／开始／结束 UTC 时间、退出状态、验证范围及遗留问题。
- 保留原始游戏资源、补丁基准、必要运行组件及用户已有修改。涉及 `gamemd.exe`、DLL、地图、MIX 资源或安装包的生成和替换时，核对基准版本、目标文件、依赖和使用状态，先在独立输出目录构建与验证，保留可追溯的原始版本。
- Windows 发布物须核对目标架构、运行库、相关配置和资源是否配套，并在实际目标环境验证。性能测试记录真实执行机器及条件，交付时说明实际验证范围及待核实项。
- 构建产物按现有工程约定放入 `build/`、`dist/`、`output/` 或模块专属输出目录，保持源码、日志和大体积二进制产物的明确归属。`.temp/MapEditor/` 含必要运行组件，清理时须保护。遵循现有 `.gitignore` 规则，不把临时数据、运行队列或无关大型构建产物加入 Git。
- 开始修改前先核对相关文件的已有改动和任务使用情况。未经用户授权，不自动发布、上传素材、提交或推送 Git，不改写他人的工作。交付给出可直接打开的文件路径，终端回复中的绝对路径放在纯文本代码块中，每行一条。
