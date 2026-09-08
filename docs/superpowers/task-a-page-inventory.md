# Task A 页面与缩放约束盘点

## 页面根节点

| 页面 | 当前根节点/来源 | 当前宿主 | 迁移目标 |
|---|---|---|---|
| 主界面 | Designer central widget | `Window._main_stack[0]` | 宿主 metrics，保留现有视觉基准 |
| 今日推荐 | `ui.tab_4` | 主窗口 `QTabWidget` | `TodayPageController` |
| 多人大厅 | `MultiPlayerWindow._lobby_page` (`QWidget`) | `scrollAreaWidgetContents_2` | 已分离，可选 `PageDialogShell` |
| 多人房间 | `MultiPlayerWindow._room_page` (`QWidget`) | `_multiplayer_embed_page` | 已分离，可选 `PageDialogShell` |
| 单人游戏 | `SinglePlayerWindow` (`QWidget`) | `_singleplayer_embed_page` | 已分离，可选 `PageDialogShell` |
| 战绩系统 | `PlayinfoSystem` (`QWidget`) | `_personal_center_embed_page` | 已分离，可选 `PageDialogShell` |
| 成就奖励 | `PlayinfoSystem.get_achievement_widget()` | `_achievement_embed_page` | 页面组件 |
| WAW 数据库 | `WAWDatabaseWindow` | `_waw_db_embed_page` | 页面组件 + 可选窗口壳 |
| WAW 总体数据 | `WawGlobalDataWindow` (`QWidget`) | `_waw_global_embed_page` | 已分离，可选 `PageDialogShell` |
| 运行设置 | `ui.scrollAreaWidgetContents_3` | 主窗口设置页 | `SettingsPageController` |
| 多人入口 | `ui.scrollAreaWidgetContents_2` | 主窗口多人入口页 | `MultiplayerLandingPageController` |
| 赞助 | `ui.tab_6` | 主窗口标签页 | `SponsorPageController` |
| 检查更新 | `EmbeddedUpdateGameUI.tabWidget` | 主窗口更新页 | 响应式 UI controller |
| 游戏说明 | `GameHelpPage` | 主窗口 `QTabWidget` | `ResponsivePage` |

## 当前约束分类

- 窗口壳约束：独立预览对话框、地图查看器和 `PageDialogShell` 可以保留初始/minimum geometry；这些尺寸不得传播到嵌入页面根。
- 媒体比例约束：二维码、旗帜、图标、地图预览和时间线画布可保留固定比例或滚动内容尺寸。
- 布局可读约束：参与者表格和数据库宽表保留列可读宽度，由滚动区提供访问，不压缩文字来适配宿主。
- 已清债务：`WAWlauncher.py` 旧递归 helper 及其旧行为测试已删除，并有清单测试防止重新引入。
- 生命周期重算：页面嵌入、重新挂载、连接状态切换、主题刷新会触发新的 `sizeHint` 和布局计算。
- 平台依赖：Windows `windll`、Qt Multimedia、Qt WebEngine 必须与纯 UI/缩放测试隔离。

## 已验证基线

- `tests/test_launcher_dpi_scaling.py` 锁定侧栏按钮的 1600/150% 基准和 DPI 换算。
- `tests/test_game_help_scaling.py` 锁定运行时 QSS 缩放幂等性、富文本字号和嵌入更新页控件缩放。
- 当前环境使用 `QT_QPA_PLATFORM=offscreen`；Windows 进程监控、音频播放和 WebEngine 不属于缩放单元测试范围。

## 迁移规则

所有生产页面通过显式视觉更新入口接收统一 metrics。新增页面必须实现页面合同并通过 dispatcher 挂载，不再允许注册到主窗口递归缩放器。

## Windows 最终验收

- 在 1920x1080、2560x1080、2560x1440、3840x2160，系统缩放 100%、125%、150%、200% 中抽取可用组合。
- 至少覆盖启动、切页、多人连接/断开、大厅/房间往返、单人配置/随机设置/存档、战绩/奖励、数据库/总体数据和主题切换。
- 验收标准是文字与控件视觉大小稳定、无覆盖或裁剪、主要操作可滚动到达；不是要求不同窗口拥有相同逻辑像素尺寸。
