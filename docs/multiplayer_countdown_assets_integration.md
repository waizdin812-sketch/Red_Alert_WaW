# 多人房间开始游戏倒计时素材接入方案

## 目标

房主点击“开始游戏”后，在房主和所有客户端的启动器中央显示 3、2、1 倒计时，并播放同步提示音；倒计时结束后再启动游戏。倒计时动画和音效应使用本地素材，运行时不依赖网络。

## 当前实现状态

相关代码位于：

- `launcher_lib/ui/multiplayer_window.py`
- `launcher_lib/core/mp_network.py`

当前版本已经完成以下流程：

1. 房主收齐所有客户端的游戏准备确认。
2. 房主计算 `start_at = time.time() + 3.0`。
3. 房主向客户端广播：

```json
{"type": "game_countdown", "game_id": "...", "start_at": 1234567890.0}
```

4. 房主和客户端根据同一个绝对时间显示倒计时。
5. 倒计时结束后，房主调用 `_perform_host_game_launch()`，客户端调用 `_perform_client_game_launch()`。
6. 旧版房主没有发送 `game_countdown` 时，客户端仍可通过 `game_launch` 进入短暂兼容倒计时。

当前数字是 `QLabel` 纯代码绘制，提示音是代码生成的短促 PCM 声音。下一步只替换显示素材和音效，不改变网络同步和启动时序。

## 素材要求

### 倒计时动画

优先级如下：

1. CC0 / Public Domain。
2. MIT、BSD、Apache-2.0 等允许随软件分发的授权。
3. 明确允许商业使用和修改的素材。

建议格式：

- 首选透明背景 `countdown_321.gif`，帧率 20 至 30 FPS。
- 或使用三张透明 PNG：`countdown_3.png`、`countdown_2.png`、`countdown_1.png`。
- 不建议使用必须联网加载的网页动画或远程 URL。
- 不要直接使用授权不明的搜索图片、短视频截帧或带水印素材。

素材放置目录建议：

```text
launcher_lib/resources/countdown/countdown_321.gif
launcher_lib/resources/countdown/countdown_tick.wav
launcher_lib/resources/countdown/LICENSE.txt
```

`LICENSE.txt` 应记录素材来源 URL、作者、授权类型、下载日期和必要的署名信息。

### 音效

优先使用 0.1 至 0.5 秒的本地 WAV 文件：

- `countdown_tick.wav`：3、2、1 每秒播放一次。
- 可选 `countdown_go.wav`：倒计时结束时播放一次。

建议参数：PCM WAV、单声道、44.1 kHz 或 48 kHz、16-bit。若素材是 MP3/OGG，建议在构建前转换为 WAV，减少 Qt 多媒体后端兼容问题。

## 动画接入方式

在 `MultiPlayerWindow._begin_launch_countdown()` 中，将当前数字 `QLabel` 替换成 `QLabel + QMovie`：

```python
from PyQt5.QtGui import QMovie

movie = QMovie(asset_path)
movie.setScaledSize(QSize(300, 260))
overlay.setMovie(movie)
movie.start()
self._launch_countdown_movie = movie
```

注意：

- 动画覆盖层仍应设置 `Qt.WA_TransparentForMouseEvents`。
- 覆盖层必须挂在 `self.window()` 上，并调用 `raise_()`。
- `_set_launch_countdown_geometry()` 继续负责窗口缩放后的居中。
- `_cancel_launch_countdown()` 必须停止并释放 `QMovie`，避免重复进入房间后动画对象累积。
- 倒计时结束时间仍由 `start_at` 决定，不能用 GIF 播放结束事件代替网络时钟。

如果素材是三张 PNG，则保留现有 50 ms 定时器，在数字变化时切换对应图片；这样可以精确匹配 `start_at`，不会受 GIF 帧数影响。

## 音效接入方式

在 `MultiPlayerWindow.__init__()` 中增加 QSoundEffect 缓存，并在第一次使用时加载本地 WAV：

```python
from PyQt5.QtCore import QUrl
from PyQt5.QtMultimedia import QSoundEffect

self._countdown_sound_effect = QSoundEffect(self)
self._countdown_sound_effect.setSource(QUrl.fromLocalFile(sound_path))
self._countdown_sound_effect.setVolume(0.65)
```

在 `_tick_launch_countdown()` 检测到数字变化时调用 `play()`。如果增加 `countdown_go.wav`，在真正调用 `_perform_host_game_launch()` 或 `_perform_client_game_launch()` 前播放一次。

建议保留当前 `QApplication.beep()` 作为素材加载失败时的降级方案。

## 搜索和下载流程

1. 使用已配置的代理访问素材站点或搜索引擎：

```bash
export http_proxy=http://star-proxy.oa.com:3128
export https_proxy=http://star-proxy.oa.com:3128
```

2. 搜索关键词示例：

- `CC0 countdown 3 2 1 transparent gif`
- `public domain countdown tick wav`
- `royalty free countdown beep wav commercial use`

3. 打开原始素材页面，确认授权文本，不以搜索结果摘要为授权依据。
4. 下载原始文件和授权说明，写入 `LICENSE.txt`。
5. 检查 GIF/PNG 是否透明、尺寸是否合适、是否有水印或不必要文字。
6. 用本地播放器或 Qt 最小测试程序确认动画和 WAV 可播放。

如果代理仍然无法访问外部站点，应暂停下载，不要把未知来源的二进制文件提交进仓库；可先使用项目当前的代码绘制实现。

## 验证清单

- 房主无客户端时可以正常倒计时并启动。
- 有多个客户端时，所有窗口都显示倒计时，启动时间基本一致。
- 客户端准备失败时，倒计时不会启动或会被取消。
- 倒计时期间点击“开始游戏”不会重复触发启动。
- 关闭房间窗口会停止动画和音效。
- 重复开始多局时，动画、定时器和音效对象不会累积。
- 旧版房主只发送 `game_launch` 时，新版客户端仍能启动。
- `PYTHONPATH=. pytest -q tests/test_multiplayer_paths.py tests/test_multiplayer_prepare_logging.py`
- `python -m py_compile launcher_lib/core/mp_network.py launcher_lib/ui/multiplayer_window.py`
- `git diff --check`

## 不应修改的部分

不要改变以下逻辑：

- `_pending_game_id`、`_pending_game_players` 的准备确认机制。
- `game_prepare`、`game_ready`、`game_prepare_failed` 的网络协议。
- `start_at` 的绝对时间同步方式。
- `_perform_host_game_launch()` 和 `_perform_client_game_launch()` 中已有的游戏启动、日志和进程监控流程。
