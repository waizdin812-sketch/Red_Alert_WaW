# Task A UI Scaling Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task with review checkpoints.

**Goal:** 把启动器改为“统一默认视觉尺度 + 响应式布局”，使嵌入页面在低分辨率和高 DPI 下完整显示、互不覆盖，并让新增页面复用同一套页面合同。

**Architecture:** `VisualScale` 读取宿主环境；`ThemeMetrics` 生成默认值和最小值；页面通过 layout 和 size policy 使用 token；`ResponsivePage` 在可用空间变化时执行页面策略。`WAWlauncher.py` 迁移期间保留兼容入口，最终只负责宿主和生命周期分发。

**Tech Stack:** Python 3, PyQt5, pytest, Qt offscreen tests.

**Spec:** `docs/superpowers/specs/2026-09-07-task-a-ui-scaling.md`

## Global Constraints

- 保留已验证页面的视觉基准并建立回归测试。
- Qt High DPI 只在宿主环境边界处理一次。
- 页面业务信号、数据加载和切换行为不变。
- 每阶段可运行、可测试、可回退。
- `1920x1080` 是压力基准，`2560x1080` 是宽屏基准。
- 不用递归 QSS 改写代替布局设计。

### Task 1: Inventory and Baselines

**Files:** `docs/superpowers/task-a-page-inventory.md`, `tests/test_task_a_scaling_inventory.py`

- [ ] 登记所有页面根节点、父子关系、stack index、嵌入路径和返回回调。
- [ ] 分类所有 `resize/move/setFixed/setMinimum/setMaximum`：窗口壳、媒体比例、布局约束或迁移债务。
- [ ] 记录每页在两个 1080p 基准下的预期完整性。
- [ ] 添加防止页面从注册表消失的测试并运行现有 DPI 测试。

### Task 2: Extract VisualScale and ThemeMetrics

**Files:** `launcher_lib/ui/ui_scaling.py`, `WAWlauncher.py`, `tests/test_ui_scaling.py`

- [ ] 先写覆盖 100%-200% DPI、1080p/1440p/4K、非法指标和不重复乘 DPR 的失败测试。
- [ ] 实现不可变 `VisualScale`、`ThemeMetrics` 和默认/最小 token，不访问 QWidget。
- [ ] 让 `WAWlauncher.py` 旧 helper 委托新模块并保持签名。
- [ ] 运行新旧缩放测试，确认已验证页面数值不变。

### Task 3: Add Responsive Page Contract

**Files:** `launcher_lib/ui/page_contract.py`, `WAWlauncher.py`, `tests/test_page_contract.py`

- [ ] 定义 `ResponsivePage.apply_visual_metrics(metrics)` 和 `relayout_for_size(size)`。
- [ ] 定义宿主 `PageHostDispatcher`，统一处理 resize、DPI、主题、attach、reparent 和状态变化。
- [ ] 测试刷新幂等、扩展 size policy 和安全换父。
- [ ] 将多人连接状态刷新接入队列化 dispatcher。

### Task 4: Separate Page Content from Window Shells

**Files:** `launcher_lib/ui/page_shell.py`, `launcher_lib/ui/multiplayer_window.py`, `launcher_lib/core/game_mixin.py`, `tests/test_embedded_page_contract.py`

- [ ] 将大厅和房间内容变成普通 QWidget 页面，保留信号。
- [ ] 独立显示时使用可选 dialog shell；嵌入时不创建窗口级几何。
- [ ] `82%`、`1080`、`800` 只允许存在于 dialog shell。
- [ ] 清除嵌入页面继承的 minimum size，设置 expanding policy。
- [ ] 验证大厅 -> 房间 -> 大厅、重新挂载和连接状态变化。

### Task 5: Migrate Multiplayer Responsive Layouts

**Files:** `launcher_lib/ui/metrics_widgets.py`, `launcher_lib/ui/multiplayer_window.py`, `tests/test_multiplayer_responsive_layout.py`

- [ ] 用可换行/分行布局替换大厅顶部固定宽度操作栏。
- [ ] 为按钮、输入框、列表项和聊天区提供默认/最小 metrics。
- [ ] 聊天内容可滚动，输入行始终可见。
- [ ] 房间 splitter、玩家行、地图预览和底部操作保持比例且不撑出页面。
- [ ] 测试两个 1080p 基准下无重叠、无越界、文字可见。

### Task 6: Migrate Singleplayer and Data Pages

**Files:** `singleplayer_window.py`, `singleplayer_save_load.py`, `playerinfo_system.py`, `battle_timeline.py`, `waw_database.py`, `waw_global_data_window.py`, `tests/test_page_responsive_layout.py`

- [ ] 为单人、战绩、奖励、数据库、全局数据页面提供 QWidget 根和 metrics hook。
- [ ] 移除页面级固定几何；媒体/预览只保留必要比例约束。
- [ ] 长表单、表格、时间线和数据库结果放入滚动区域。
- [ ] 工具栏和操作行定义窄宽度行为。
- [ ] 测试页面完整性、子控件边界、文字可见和切换稳定性。

### Task 7: Migrate Existing Verified Pages

**Files:** `WAWlauncher.py`, `style_mixin.py`, today/settings/help/update modules, existing tests

- [ ] 让已验证页面使用 metrics 默认值，同时锁住当前视觉基准。
- [ ] 主题替换和状态变化统一调用 dispatcher。
- [ ] 每迁移一组页面运行全部相关测试。

### Task 8: Remove Recursive Geometry Scaling

**Files:** `WAWlauncher.py`, migrated modules, `tests/test_page_responsive_layout.py`

- [ ] 每个页面通过显式 hook 后，从 `_screen_height_page_roots()` 移除。
- [ ] 停止递归修改已迁移页面的 fixed/minimum/maximum geometry。
- [ ] 所有页面迁移完成后删除 QSS 尺寸/字体正则改写。
- [ ] 保留未迁移页面的兼容 wrapper，直到合同测试通过。
- [ ] 测试重复刷新不累乘字体、padding 或几何。

### Task 9: Regression Matrix and New Page Guide

**Files:** `docs/superpowers/task-a-scaling-guide.md`, `tests/test_scaling_regression_matrix.py`, existing scaling tests

- [ ] 覆盖 1920x1080、2560x1080、2560x1440、3840x2160 和 100%-200% DPI 模型。
- [ ] 覆盖切页、换父、主题、启用状态、连接状态和重新挂载。
- [ ] 除明确滚动区域外，所有子控件必须位于页面 rect 内。
- [ ] 文档说明新页面如何声明 metrics、布局策略、窄屏行为和滚动边界。
- [ ] 运行完整测试并记录 Windows-only 手工检查项。

## Rollback Strategy

每个页面迁移均为 opt-in。移除 hook 注册即可回到旧适配器；旧递归适配器只在所有目标页面通过回归矩阵后删除。

## Completion Criteria

- 两个 1080p 基准下页面不重叠、不裁剪、不丢失主要控件。
- 默认视觉尺寸来自单一 `VisualScale`/`ThemeMetrics` 管线。
- 空间适应由 Qt layout 和页面策略完成。
- 嵌入页面不拥有独立窗口几何。
- 新页面无需修改 `WAWlauncher.py` 的页面专用缩放分支。
