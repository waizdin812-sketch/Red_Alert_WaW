# 启动后窗口拖动卡顿检查（2026-10-24）

## 方法与范围

在 waw2 环境创建真实 QApplication 和 WAWlauncher.Window，沿用 High DPI 设置及当前用户配置，显示窗口后采样约 14 秒。16ms QTimer 记录 GUI 事件循环间隔，独立 Python 线程在事件间隔超过 150ms 时每 50ms 采集主线程栈。临时包装部分方法计时，无产品代码修改。诊断入口直接创建 Window，未经过正常入口的管理员提权流程；未实际操作鼠标拖动。结果证明启动期间主线程停顿，不是拖动端到端延迟测量，也不能排除启动稳定后的其他问题。采样及系统负载会影响具体数字。

## 实测结果

| 路径 | 观测 |
|---|---|
| 首页媒体初始化 `_start_homepage_playback` | 385.55ms；事件循环间隔 385.76ms |
| MIX 完成后的看板娘初始化 | 事件循环间隔 767.38ms；采样栈进入 `get_rgba_frame` 的 RGB/遮罩视频读取、NumPy 合成，以及 `_build_pixmap_cache` |
| 多人大厅自动预热 | `_construct_multiplayer_window` 213.67ms；事件循环间隔 226.84ms |
| 首次显示几何处理 | 0.07ms |

14 秒内共 3 次事件间隔超过 100ms。未点击页面入口；结束时 `_multiplayer_window` 已创建，`_singleplayer_window`、`_waw_database_window`、`_record_system_window` 均未创建。

原始证据见 `launcher_startup_latency_20261024.jsonl`。

## 代码机制

- `WAWlauncher.py` 的 `mouseMoveEvent` 在 GUI/Python 主线程接收鼠标事件并调用 `self.move()`。主线程执行长任务时，鼠标仍能移动，窗口却不能及时响应。
- `InitMixin._start_deferred_mix_loading` 本身使用后台线程加载 MIX；完成后通过 QueuedConnection 回到主线程 `_finish_deferred_mix_loading`，同步初始化看板娘。
- 看板娘初始化读取 RGB 与遮罩视频、合成 RGBA、建立 pixmap 缓存，当前属于主线程工作。
- MIX 完成回调还调用 `_schedule_multiplayer_warmup`，1500ms 后通过 QTimer 在主线程调用 `_construct_multiplayer_window`。虽然注释说 small slices，实际预热函数直接执行整次构造，并未分片。
- 多人构造触发 `mix_localmd` 属性读取 `ra2md.mix`，以及大厅/房间控件构造。因此“原本懒加载的资源”也会被自动预热提前触发。
- `_HomepageFramePlayer._next_frame` 也在主线程定时读取视频、颜色转换、复制 QImage 并更新 QPixmap；属于持续性能风险，但本次没有证明它在稳定运行阶段造成明显长停顿。
- QTimer 只延迟执行，既不自动创建后台线程，也不自动将长任务拆成短片段。

## 建议顺序

1. 取消启动时主动构造多人大厅，保留点击按需加载；首次点击的构造开销仍需另行优化。
2. 看板娘视频读取、遮罩合成移至 worker，GUI 线程接收结果并分批建立/应用 pixmap，避免一次性长回调。
3. 首页媒体打开及视频帧解码采用 worker，GUI 线程只负责显示最新帧；队列需要有界，避免积压。
4. 独立评估 startSystemMove 原生拖动与现有手工 move 的兼容性。它不能替代消除主线程长任务。

本次仅诊断，未修改启动器行为。项目 skill 已记录 waw2 环境和根目录启动命令，无需再次提醒。

## 已实施方案与复测

2026-10-24 完成以下实现：

- 看板娘 RGB/遮罩视频解码、RGBA 合成、独立 QImage 缓存和头像数据加载通过 `BackgroundAssets` 在 daemon worker 执行。完成结果用显式 Qt QueuedConnection 送回拥有者线程。工作线程不创建 QWidget/QPixmap，不修改主线程缓存字典。
- GUI 线程只提交完整动画结果、转换当前播放帧为 QPixmap，并按帧缓存。避免启动时一次性转换全部帧。切换动画期间继续显示旧动画；失败保留旧动画；取消和过期结果不覆盖新选择；窗口销毁后的结果被丢弃。
- 原 MIX worker 在完成前准备 localmd（ra2md.mix）、cameo 调色板、控件 PNG 路径及房间背景 QImage。大厅 GUI 构造只接收已准备的数据，不隐式访问 `mix_localmd` 属性。后台准备也预先导入多人模块，避免 GUI 回调承担首次导入。
- MIX 就绪后立即排队构建大厅，取消原来的 1.5 秒额外延迟。大厅预构建不导航、不创建房间页。修复已预构建大厅首次打开时未挂载的问题。
- 玩家进入大厅后开始按 8ms 定时器分步准备隐藏房间，玩家行逐行创建，国旗图标在八行间复用。页面从构造起就在最终样式祖先下，减少反复整树 reparent/polish；隐藏的 ResponsiveSections 在构造期间延后最小尺寸计算/重排。
- 提前点击创建/加入时显示准备状态，防止重复排队，完成后重新走正常校验。断线、离开大厅或选中的房间变化后，不继续原来的加入操作。不会在准备控件时提前创建网络房间。
- 修复隐藏房间参与大厅重排时的 `metrics` 未赋值异常；隐藏房间不再参与大厅的重排，显示后通过现有页面 dispatcher 按实际尺寸布局。

### 最终复测

使用 waw2 和真实 QApplication/Window，保持 DPI 设置与当前用户配置。临时诊断入口与前次相同，额外在约 10 秒打开多人页并等待房间准备，12 秒显示房间，14 秒返回大厅，16 秒结束。未连接服务器，未实际创建/加入网络房间，未实际操作鼠标拖动。

| 指标 | 最后一次观测 |
|---|---:|
| 看板娘主线程初始化（控件壳与任务派发） | 17.03ms |
| 多人数据/图片准备（MixDataLoader 工作线程） | 285.62ms |
| 大厅主线程构造 | 12.84ms |
| 房间分步准备完成（含打开大厅的时间） | 569.83ms |
| 16 秒内最大 GUI 事件循环间隔 | 128.65ms |
| 超过 100ms 的 GUI 事件循环间隔 | 2 次，分别约 113ms、129ms |

启动后的前 10 秒没有采到超过 100ms 的 GUI 事件间隔。进入大厅前房间页不存在，看板娘已加载 73 帧。全流程无未捕获异常、faulthandler 输出或实际 traceback。日志原有 `[TRACE] button4` 使用 CRITICAL 级别，不能单凭此级别认定崩溃。

原始证据：`launcher_startup_latency_after_20261024.jsonl`。首页媒体初始化本次约 30ms，但它不在本次改动范围内，缓存/运行状态变化影响很大，不能把它与前次 386ms 的差异归因于本次实现。

### 验证与限制

waw2 下 30 项相关测试通过，覆盖工作线程/GUI 线程交接、失败、过期结果、销毁、按播放帧转换缓存、大厅不创建房间、房间分批构建、重复请求、隐藏布局和选中房间变化等，以及已有多人/样式/resize 回归。

另运行过 `test_multiplayer_paths.py`；其中 `test_host_and_client_launch_use_same_root` 失败。已从 Git HEAD 提取修改前的原始 multiplayer_window.py，重复执行该测试并得到同一断言失败，确认不是本次改动引入。未修改与本任务无关的游戏启动实现。

这些数字是单机、单次采样，不能保证所有机器的时间。QWidget 构建、QPixmap 提交和最终显示仍属于 GUI 线程；分步准备降低连续占用，不承诺零停顿。常规路径下用户停留在大厅期间即可准备完房间，提前点击仍可能等待约半秒；网络连接/入房握手及地图预览是另外的异步步骤，不包含在控件准备时间内。
