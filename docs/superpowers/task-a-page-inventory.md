# Task A 页面与缩放约束盘点

## 页面根节点

| 页面 | 当前根节点/来源 | 当前宿主 | 迁移目标 |
|---|---|---|---|
| 主界面 | Designer central widget | `Window._main_stack[0]` | 保留现有视觉基准 |
| 今日推荐 | `ui.tab_4` | 主窗口 `QTabWidget` | 使用统一 metrics |
| 多人大厅 | `MultiPlayerWindow._lobby_page` | `scrollAreaWidgetContents_2` | 独立 `QWidget` 页面 |
| 多人房间 | `MultiPlayerWindow._room_page` | `_multiplayer_embed_page` | 独立 `QWidget` 页面 |
| 单人游戏 | `SinglePlayerWindow` central/page stack | `_singleplayer_embed_page` | 页面组件 + 可选窗口壳 |
| 战绩系统 | `PlayinfoSystem` central/page stack | `_personal_center_embed_page` | 页面组件 + 可选窗口壳 |
| 成就奖励 | `PlayinfoSystem.get_achievement_widget()` | `_achievement_embed_page` | 页面组件 |
| WAW 数据库 | `WAWDatabaseWindow` | `_waw_db_embed_page` | 页面组件 + 可选窗口壳 |
| WAW 总体数据 | `WawGlobalDataWindow` | `_waw_global_embed_page` | 页面组件 + 可选窗口壳 |
| 检查更新 | `EmbeddedUpdateGameUI.tabWidget` | 主窗口更新页 | 使用统一 metrics |
| 游戏说明 | `game_help_page` | 主窗口 `QTabWidget` | 使用统一 metrics |

## 当前风险分类

- 窗口级尺寸混入页面：`MultiPlayerWindow` 初始化中的 `82%`、`1080`、`800`；多个 `QDialog/QMainWindow` 页面仍保留 `resize/move`。
- 页面级固定约束：多人大厅/房间、单人保存读取、数据库和更新页面存在 `setFixedSize`、`setMinimum*` 及 QSS 固定尺寸。
- 多套缩放来源：`WAWlauncher.py` 的 screen-height adapter、`SCALE_FACTOR` 生成的样式、页面自身 QSS、Qt High DPI。
- 生命周期重算：页面嵌入、重新挂载、连接状态切换、主题刷新会触发新的 `sizeHint` 和布局计算。
- 平台依赖：Windows `windll`、Qt Multimedia、Qt WebEngine 必须与纯 UI/缩放测试隔离。

## 已验证基线

- `tests/test_launcher_dpi_scaling.py` 锁定侧栏按钮的 1600/150% 基准和 DPI 换算。
- `tests/test_game_help_scaling.py` 锁定运行时 QSS 缩放幂等性、富文本字号和嵌入更新页控件缩放。
- 当前环境使用 `QT_QPA_PLATFORM=offscreen`；Windows 进程监控、音频播放和 WebEngine 不属于缩放单元测试范围。

## 迁移规则

页面迁移前保留现有适配器；迁移后页面通过显式视觉更新入口接收统一 metrics。只有完成页面合同测试后，才能从主窗口递归根节点中移除该页面。
