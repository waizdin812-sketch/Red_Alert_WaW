# Task A UI Scaling Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task with review checkpoints.

**Goal:** 把启动器改为“统一默认视觉尺度 + 响应式布局”，使嵌入页面在低分辨率和高 DPI 下完整显示、互不覆盖，并让新增页面复用同一套页面合同。

**Architecture:** `VisualScale` 读取宿主环境；`ThemeMetrics` 生成默认值和最小值；页面通过 layout 和 size policy 使用 token；`ResponsivePage` 在可用空间变化时执行页面策略。`WAWlauncher.py` 迁移期间保留兼容入口，最终只负责宿主和生命周期分发。

**Tech Stack:** Python 3, PyQt5, pytest, Qt offscreen tests.

**Spec:** `docs/superpowers/specs/2026-09-07-task-a-ui-scaling.md`

## Execution Status

- 2026-09-08 收口：生产生命周期已停止调用 `_apply_additional_page_visual_scaling`。resize、换屏、DPI 和主题变化只创建一个 `ThemeMetrics` 快照并经 dispatcher 下发；旧递归 helper 暂时仅作为兼容 API 留存，不再影响真实页面。
- 多人大厅/房间完整 metrics 增量：大厅房间名、状态、玩家/房间列表、聊天显示与输入，房间筛选、地图列表、聊天输入、发送按钮及固定玩家槽位均接入统一刷新。连接状态覆盖 QSS 后由页面 dispatcher 幂等恢复视觉值，关键回归 6 项通过。
- 单人主配置 metrics 增量：地图筛选、设置按钮、地图列表、参与者行、选项、观察者行、滑块值和预览提示接入统一刷新。八行参与者区按 metrics 重算内容高度/宽度，空间不足继续通过已有滚动区访问，观察者/槽位回归 3 项通过。
- 战绩时间线/奖励/数据库动态内容增量：时间线工具栏改为标题行 + 可换行控制行；奖励卡片、音乐包按钮和进度条由奖励页面 dispatcher 动态刷新；数据库单位卡片和模拟结果面板在搜索/对比动态重建后请求 metrics 刷新。相关组合回归 47 项通过。
- 已验证页面迁移：检查更新、游戏说明、运行设置、今日推荐、多人入口和赞助页面均已拥有 controller/ResponsivePage 合同，生产根不再进入旧递归清单。

- 页面/窗口壳分离增量：`MultiPlayerWindow`、`SinglePlayerWindow`、`PlayinfoSystem` 和 `WawGlobalDataWindow` 已改为普通 `QWidget`；多人/单人构造期的 `82%`、`1080`、`800`、居中逻辑已移至可选 `PageDialogShell`。数据库此前已是 `QWidget`。嵌入页面不再携带顶层窗口几何；多人/单人/全局数据/时间线关键回归通过。大厅与房间完整联网状态切换、Windows 独立 shell 实机显示仍待验收。
- 全局数据 metrics 补充：标题、筛选下拉框、状态文本、刷新按钮和表格行高统一由 `ThemeMetrics` 刷新；换父、主题和 DPI 刷新不再只覆盖刷新按钮。
- 多人状态刷新解耦：大厅和房间的实际内容根分别绑定 `PageHostDispatcher(content, multiplayer_controller)`；连接状态变化只请求页面队列刷新，不再回调主窗口旧递归缩放器。大厅挂载时的 280 高度下限和旧刷新调用已删除，动态多人根也已从旧扫描注册中移除。
- 数据库 metrics 补充：左右 `UnitSearchPanel` 的输入框、浮动建议列表字体/高度/间距已接入根页面的统一刷新；媒体图标的固定正方形继续作为比例约束保留。
- 战绩根迁移：`PlayinfoSystem` 使用普通根布局承载页面栈，删除构造期 `1680x1080`；核心操作按钮和对局下拉框接入统一 metrics，签到/刷新按钮不再固定宽度。
- 页面 dispatcher 新增根节点主题/字体/调色板变化监听，测试覆盖外部样式替换后恢复 metrics 且无刷新循环。新增 `docs/superpowers/task-a-scaling-guide.md`，明确页面合同、迁移兼容边界和验收要求；完整 Task 9 仍未完成。

- 页面清单已有初稿；真实窗口截图、逐控件约束清单尚未完成。
- `ui_scaling.py` 已抽离旧屏幕高度公式，68 个原相关测试通过；这不代表新版默认/最小 token 或响应式布局已经完成。
- `page_contract.py` 已实现页面级队列刷新，3 个测试覆盖重复请求合并、尺寸传递和换父。宿主统一分发、主题/业务状态接入仍待完成。
- 各页面迁移及 Windows 多屏视觉验收均未完成。
- 数据库增量：已移除根页面 `1600x1300` 最小尺寸和构造期 resize；属性/武器/护甲列按滚动视口可用宽度切换横排与纵排，超宽内容允许横向滚动。
- 数据库回归覆盖空页 `480x480`、`900x600`，嵌入容器边界与滚动条可访问性，以及 `1000 -> 480 -> 1000` 宽度变化后的列布局。尚未覆盖真实单位完整动态数据、宿主递归适配器影响和 Windows DPI；Task 6 不标记完成。
- 宿主分发增量：dispatcher 支持内容根与 hook 控制对象分离；通用嵌入入口绑定具备两个 hook 的页面，主窗口刷新可到达包装容器内部已注册的 dispatcher。已补内容尺寸来源与嵌套分发测试；各页 hook 完整性、旧/新适配器互斥和业务状态覆盖仍待完成，Task 3 不标记完成。
- 全局数据增量：取消构造期固定窗口尺寸要求，标题和筛选组使用换行布局；空数据状态在 480/640/1000 宽度的嵌入测试覆盖控件边界与互不重叠。完整数据、长地图名、状态切换和统一 metrics 仍待迁移。
- 换行布局已修正子控件 height-for-width 高度分配，长文本测试复现并修复了需要 641 高度却只分配 101 的裁剪问题。
- 存档读取页增量：列表不再固定 820 宽或最小 300 高，而是占据剩余空间并保留宽屏最大 820、居中显示。480x360/640x480/1000x700 测试覆盖页面尺寸、按钮边界、不重叠、末项滚动到达和选中后载入启用。单人设置主页面与统一 metrics 尚未完成。
- 全局数据补充长地图名场景：三种嵌入宽度的控件边界测试通过；这不代表下拉弹出列表、全部加载状态或真实字体视觉验收完成。
- 房间准备按钮增量：状态变化统一从基准样式生成字号、padding、边框和圆角；解除固定最大高度，最小高度尊重 Qt 内容需求。回归覆盖准备/取消准备反复切换不累积 QSS，以及小/大/小 metrics 切换后高度不小于 minimumSizeHint。其他房间按钮、真实联机状态链和完整房间布局仍待迁移。
- 公共 control helper 已先应用字体/样式再测量 minimumSizeHint，避免设计高度小于文字加 padding 所需高度。房间开始/离开按钮已接入基准样式生成，保留状态颜色并更新字号、padding、边框、圆角；真实房间布局、旧适配器互斥与 Windows 视觉验证仍未完成。
- 控件级互斥增量：使用显式 style_factory 的 control helper 标记 visualMetricsManaged，旧单控件适配入口跳过这些控件；没有工厂的部分迁移控件继续兼容。测试复现了 27 高按钮被旧适配器再次缩为 14，并验证修复后保持原 metrics、未迁移按钮仍正常缩放。页面级递归适配删除和主题/业务全链路覆盖仍待完成，Task 8 不标记完成。
- 主窗口几何增量：保留约半屏面积的初始化算法，但不再 setFixedSize 锁定永久尺寸，优先采用窗口所在屏幕。测试覆盖初始尺寸位于可用区域以及后续缩小/恢复。真实主界面布局、无边框缩放交互与 resizeEvent 中的旧控件尺寸逻辑仍待迁移，Task 7 不标记完成。
- 多人房间布局增量：根据页面逻辑宽度在 900 处切换顶层 splitter 方向；窄屏时玩家区/复选框和三个滑块改为纵向，宽屏恢复横向。保留地图预览比例和滚动内容，不再靠压缩表格列解决窄屏问题。相关 26 项关键回归通过；完整房间状态、动态玩家行和 Windows 验收仍待完成。
- 单人配置增量：主配置页已有独立滚动容器，新增随机设置页继承 ResponsivePage 并接入 metrics dispatcher；随机设置按钮从固定尺寸改为 metrics 最小尺寸，选项内容继续由滚动区承载。参与者表格、预览断点和全单人业务状态仍待完善。
- 单人宿主转发：单人窗口的 metrics/尺寸刷新现在会转发到随机设置和存档子页，切页后不再回到构造期样式。
- 主窗口旧特判继续削减：移除 resizeEvent 对多人说明、鸣谢、运行设置、高度首页背景和二维码的逐次几何重写；这些页面回到自身 layout/scroll/资源比例管理。主界面剩余音乐、侧栏和首页按钮适配仍待审计。
- 战绩时间线增量：PlayinfoSystem 的 metrics/尺寸刷新转发到 BattleTimelinePage；时间线下拉框、缩放按钮使用公共 control helper，工具栏间距按窄屏调整，避免切页后回退旧尺寸。
- 页面级互斥增量：ResponsivePage、多人窗口标记 `responsivePageManaged`；旧递归适配器跳过已迁移页面及其子树，未迁移页面保留兼容路径。关键旧适配器/页面测试 36 项通过。仍需逐页完成迁移后删除兼容路径，不能以当前标记覆盖未迁移页面。
- 主界面/战绩清理：移除主窗口旧适配器中 `frame/frame_2` 的每次 resize 最小宽度改写；战绩嵌入模式同时清理 QMainWindow central widget 的最小尺寸。编译与关键页面回归 49 项通过。
- 单人主配置断点：`_configuration_splitter` 按 900 逻辑宽度切换地图区与配置/预览区的横向/纵向排列，避免窄屏下五列参与者表格与地图列表争夺同一行宽度。关键回归 30 项通过；参与者表格内部横向访问和真实数据状态仍需 Windows/完整页面验收。
- 奖励页合同增量：成就奖励嵌入根节点继承 ResponsivePage，保存滚动区和根布局引用，在 metrics/尺寸刷新时清理根约束并更新页面节奏。奖励卡片已使用换行布局；卡片内部业务状态和真实奖励数据仍待实机验收。
- 单人参与者可访问性：五列参与者表格置于独立横向滚动区，保留列可读宽度和固定槽位高度；窄屏断点同时移除观察者/滑块布局的 300 右边距。多人房间同类观察者/滑块边距也随 900 断点调整。关键回归 14 项通过。
- 刷新链拆分：主界面视觉刷新不再隐式递归内容页；resize 后显式调用统一页面刷新，屏幕 geometry/DPI 变化也更新 ThemeMetrics。多人大厅/房间内容根标记为 responsivePageManaged，旧适配器以这些根扫描时也会跳过整棵子树。
- 今日/标签页响应：今日推荐旗帜和说明框保留视觉基准高度/最大宽度但允许横向收缩；游戏说明与更新页标签栏启用 Qt 滚动按钮，窄屏保持标签视觉尺寸并允许访问全部标签。
- 数据页面合同：数据库、全局数据页面标记 responsivePageManaged，并实现 embedded mode、metrics、relayout hook；通用嵌入入口自动调用 set_embedded_mode(True)。编译与相关回归 38 项通过。

## Constraints

- 保留已验证页面的视觉基准并建立回归测试。
- Qt High DPI 只在宿主环境边界处理一次。
- 页面业务信号、数据加载和切换行为不变。
- 每阶段可运行、可测试、可回退。
- `1920x1080` 是压力基准，`2560x1080` 是宽屏基准。
- 不用递归 QSS 改写代替布局设计。

### Task 1: Inventory and Baselines

**Files:** `docs/superpowers/task-a-page-inventory.md`, `tests/test_task_a_scaling_inventory.py`

- [x] 登记所有页面根节点、父子关系、嵌入路径和迁移目标。
- [x] 分类 `resize/move/setFixed/setMinimum/setMaximum`：窗口壳、媒体比例、布局可读约束或迁移债务。
- [x] 记录页面基准与 Windows 最终验收组合。
- [x] 添加防止页面从迁移清单消失、恢复窗口根或恢复旧递归器的合同测试。

### Task 2: Extract VisualScale and ThemeMetrics

**Files:** `launcher_lib/ui/ui_scaling.py`, `WAWlauncher.py`, `tests/test_ui_scaling.py`

- [x] 覆盖 100%-200% DPR/DPI、1080p/1440p/4K、非法指标和不重复乘 DPR。
- [x] 实现不可变 `VisualScale`、`ThemeMetrics` 和默认/最小 token，不访问 QWidget。
- [x] 主窗口和页面统一使用 `VisualScale`/`ThemeMetrics`；旧页面 helper 已删除。
- [x] 运行缩放与已验证页面关键回归，确认基准幂等。

### Task 3: Add Responsive Page Contract

**Files:** `launcher_lib/ui/page_contract.py`, `WAWlauncher.py`, `tests/test_page_contract.py`

- [x] 定义 `ResponsivePage.apply_visual_metrics(metrics)` 和 `relayout_for_size(size)`。
- [x] 定义宿主 `PageHostDispatcher`，统一处理 resize、DPI、主题、attach、reparent 和状态变化。
- [x] 测试刷新幂等、扩展 size policy、安全换父和外部样式替换。
- [x] 将多人连接状态刷新接入队列化 dispatcher。
- [x] 主窗口 resize、DPI、主题和换屏使用同一 metrics 快照统一分发。

### Task 4: Separate Page Content from Window Shells

**Files:** `launcher_lib/ui/page_shell.py`, `launcher_lib/ui/multiplayer_window.py`, `launcher_lib/core/game_mixin.py`, `tests/test_embedded_page_contract.py`

- [x] 将大厅和房间内容变成普通 QWidget 页面，保留信号。
- [x] 独立显示时使用可选 dialog shell；嵌入时不创建窗口级几何。
- [x] `82%`、`1080`、`800` 只允许存在于 dialog shell。
- [x] 清除嵌入页面继承的 minimum size，设置 expanding policy。
- [x] 关键回归覆盖大厅/房间切换、重新挂载和连接状态刷新合同。

### Task 5: Migrate Multiplayer Responsive Layouts

**Files:** `launcher_lib/ui/metrics_widgets.py`, `launcher_lib/ui/multiplayer_window.py`, `tests/test_multiplayer_responsive_layout.py`

- [x] 用可换行/分行布局替换大厅顶部固定宽度操作栏。
- [x] 为按钮、输入框、列表项和聊天区提供默认/最小 metrics。
- [x] 聊天内容可滚动，输入行始终可见。
- [x] 房间 splitter、玩家行、地图预览和底部操作保持比例且不撑出页面。
- [x] 自动边界/布局回归覆盖 480x360、640x480、1000x700、1600x900；Windows 两个 1080p 基准仍需实机视觉确认。

### Task 6: Migrate Singleplayer and Data Pages

**Files:** `singleplayer_window.py`, `singleplayer_save_load.py`, `playerinfo_system.py`, `battle_timeline.py`, `waw_database.py`, `waw_global_data_window.py`, `tests/test_page_responsive_layout.py`

- [x] 为单人、战绩、奖励、数据库、全局数据页面提供 QWidget 根和 metrics hook。
- [x] 移除页面根级固定几何；媒体/预览只保留必要比例约束。
- [x] 长表单、表格、时间线和数据库结果放入滚动区域。
- [x] 工具栏和操作行定义窄宽度行为。
- [x] 关键页面完整性、动态控件边界、文字可见和切换稳定性已有自动回归；真实业务数据的 Windows 视觉确认仍待执行。

### Task 7: Migrate Existing Verified Pages

**Files:** `WAWlauncher.py`, `style_mixin.py`, today/settings/help/update modules, existing tests

- [x] 让已验证页面使用 metrics 默认值，同时锁住当前视觉基准。
- [x] 主题替换和状态变化统一调用 dispatcher。
- [x] 每组迁移均运行对应关键回归；最新组合回归 55 项通过。

### Task 8: Remove Recursive Geometry Scaling

**Files:** `WAWlauncher.py`, migrated modules, `tests/test_page_responsive_layout.py`

- [x] 每个生产页面通过显式 hook 后，从 `_screen_height_page_roots()` 移除。
- [x] 停止生产生命周期递归修改页面的 fixed/minimum/maximum geometry。
- [x] 删除旧 QSS 尺寸/字体正则 helper 本体及其旧行为测试。
- [x] 新增清单守卫，禁止旧递归 API 重新进入主窗口。
- [x] 测试重复刷新不累乘字体、padding 或几何。

### Task 9: Regression Matrix and New Page Guide

**Files:** `docs/superpowers/task-a-scaling-guide.md`, `tests/test_scaling_regression_matrix.py`, existing scaling tests

- [x] 模型覆盖 1920x1080、2560x1080、2560x1440、3840x2160 和 100%-200% DPI/DPR。
- [x] 自动测试覆盖切页相关合同、换父、主题、启用/连接状态和重新挂载。
- [x] 通用页面边界测试验证非滚动子控件位于 content rect 内，滚动区保留长内容访问能力。
- [x] 文档说明新页面如何声明 metrics、布局策略、窄屏行为和滚动边界。
- [x] 已运行完整测试套件并修复唯一音乐兼容回归；Windows-only 手工检查项已记录，尚需在 Windows 实机执行。

## Rollback Strategy

页面迁移为显式 opt-in。旧递归适配器已经删除；回退单页改动时仍必须保留页面合同，不能恢复到主窗口递归 QSS/几何改写。

## Completion Criteria

- 两个 1080p 基准下页面不重叠、不裁剪、不丢失主要控件。
- 默认视觉尺寸来自单一 `VisualScale`/`ThemeMetrics` 管线。
- 空间适应由 Qt layout 和页面策略完成。
- 嵌入页面不拥有独立窗口几何。
- 新页面无需修改 `WAWlauncher.py` 的页面专用缩放分支。
