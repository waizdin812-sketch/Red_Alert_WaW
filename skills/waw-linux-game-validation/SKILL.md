---
name: waw-linux-game-validation
description: 在 Linux 上为 Red_Alert_WaW 建立隔离的 Wine 与 Xvfb 环境，复现游戏界面、检查点击和退出、保存截图，并对照源码验证修改。也适用于用户只允许离线检查的情况。
---

# 在 Linux 上验证 WaW 游戏界面

先确定验收的是哪一次状态变化。例如，结算面板居中、按下“继续”时高亮、松开后离开结算页，是三个可以分别观察的结果。用户说“不要运行游戏”或“我自己验”时，直接做下面的离线检查。既有截图只代表产生它的那一版。

## 准备隔离副本

在项目根目录运行下面的准备命令。每次用例的游戏副本、Wine 前缀、脚本和日志放在独立的 `/tmp` 目录。供用户查看的截图保存在工作区 `.temp`。

```sh
export game_root="$PWD"
export case_dir="$(mktemp -d /tmp/waw-ui-XXXXXX)"
export shot_dir="$game_root/.temp/窗口菜单实测/$(basename "$case_dir")"
mkdir -p "$case_dir/game" "$shot_dir"
export WINEPREFIX="$case_dir/prefix"
```

从可用的游戏安装复制本次的 `gamemd.exe`、`Syringe.exe`、DLL、INI、启动批处理及对应的 `spawn.ini`、`spawnmap.ini`。只读 MIX 可以链接到同一版本的完整安装。INI、存档、日志以及要切换的二进制使用独立副本。若复用已经初始化的 Wine 前缀，先确认它已关闭，再复制到本次 `WINEPREFIX`。记录 EXE、渲染器、候选 DLL 的 SHA-256，以及实际选用的地图和游戏启动参数。

## 启动与取证

运行实测时，将支持 x86 程序的 Wine 加入 PATH，并用同一个安装目录的 `wine` 和 `wineserver`。本项目曾用 Wine 10.0 WoW64。以下示例使用 2560×1600 虚拟桌面。把截图和输入操作放在同一 Xvfb 会话，避免读到另一个屏幕。

```sh
xvfb-run -a -s '-screen 0 2560x1600x24 -nolisten tcp' bash
cd "$case_dir/game"
export WINEDLLOVERRIDES='ddraw=n,b;mscoree,mshtml='
export LIBGL_ALWAYS_SOFTWARE=1
export WINEDEBUG=-all
trap 'wineserver -k; wineserver -w' EXIT
wine cmd /c start.bat >"$case_dir/wine.log" 2>&1 &
launcher_pid=$!
```

示例 `start.bat` 内容为 `@Syringe.exe "gamemd.exe" -SPAWN -LOG`。以当前启动器实际调用为准，批处理不能另用 `start` 将游戏脱离等待。检查该副本新生成的 `syringe.log`，确认参数、模块识别和握手结果。通过 `DEBUG.txt` 和整屏画面确认已进入目标场景。只测一个实例；软件渲染拖慢机器时可以降低 Mesa 的 `LP_NUM_THREADS`，用户要求停止时立即退出本次前缀。

在虚拟屏幕内使用 XTEST 发送指针移动、按下和松开。以下函数可直接放入同一会话中的 Python 测试脚本。依赖 python-xlib 和 Pillow。

```python
import os
import time
from pathlib import Path
from PIL import Image
from Xlib import X, display
from Xlib.ext import xtest

dpy = display.Display()
root = dpy.screen().root
out = Path(os.environ["shot_dir"])

def snap(name):
    size = root.get_geometry()
    raw = root.get_image(0, 0, size.width, size.height, X.ZPixmap, 0xffffffff)
    # 上面的 Xvfb 使用 24 位真彩色，像素占 4 字节。
    Image.frombytes("RGB", (size.width, size.height), raw.data,
                    "raw", "BGRX").save(out / (name + ".png"))

def pointer(event, **kwargs):
    xtest.fake_input(dpy, event, **kwargs)
    dpy.sync()
    time.sleep(0.15)
```

先 `snap("before")`，用原图坐标执行 `pointer(X.MotionNotify, x=x, y=y)`、`pointer(X.ButtonPress, detail=1)`，截取按下态，再执行 `pointer(X.ButtonRelease, detail=1)`。等待可识别的新页面、复选框状态或游戏进程退出，再截取结果。若在缩略图上量点，先按桌面和缩略图的宽、高分别换算到原始像素。保留完整黑边和侧栏，才能量出上下、左右边距。

对菜单问题，在相同游戏分辨率和桌面分辨率下比较基线与候选版本。设置页可切换“目标线”并返回，结合 `RA2MD.INI` 的 `UnitActionLines` 核实。结算测试可在隔离地图副本里设置短局胜利条件，等待成绩和按钮就绪，再点“继续”。同时检查按住后拖出按钮再松开会留在原页。记录窗口消失或后续画面的时间，以及 `wait "$launcher_pid"` 返回值。退出 Xvfb 会话时由上面的 trap 清理专用 Wine 前缀，随后核对本次游戏及虚拟屏幕进程已结束。

## 离线检查和修改

1. 对照启动器的 `launcher_lib/core/display_mode.py`、根目录 `ddraw.ini` 的 `[ddraw]` / `[gamemd]` 及用例的 `RA2MD.INI`，列出桌面、游戏画布、按钮三种坐标。测旧图时保留截图对应的 DLL 版本。
2. 用 `pefile` 读取对话框资源、导出表和 Syringe 的 `.syhks00` 登记，结合当前版本源码及反汇编，将绘制矩形、按下反馈、父窗口命令分别追到消费者。改动应落在出现偏差的那一步。
3. 交叉编译 x86 成品，检查依赖和登记项，并用可控的窗口矩形、按下/松开序列测试边界。向用户明确哪些结论来自实际游戏、哪些来自离线测试，以及还需玩家确认的交互。
