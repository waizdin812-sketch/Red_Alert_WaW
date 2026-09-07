# Task A UI Scaling Specification

## Goal

所有主窗口内页面在不同分辨率、系统缩放率和 DPI 环境下保持一致的视觉比例；新增页面不再需要在 `WAWlauncher.py` 中增加页面专用缩放分支。

## Scope

- 多人大厅、多人房间、单人游戏、战绩系统、奖励系统、数据库、全局数据页面。
- 已验证的主界面、今日推荐、运行设置、检查更新和游戏说明页面必须保持现有视觉基准。
- 嵌入页面不得依赖顶层窗口尺寸，不得通过 `resize()`、`move()` 或窗口级 `setFixedSize()` 决定内容布局。

## Non-goals

- 不保证不同实体显示器上的真实毫米尺寸完全相同；系统无法可靠获知显示器物理尺寸。
- 不在第一阶段重做页面视觉主题或业务逻辑。

## Required Invariants

1. 每次缩放只由一个 `VisualScale` 上下文驱动。
2. Qt logical pixels、DPI/device-pixel-ratio 和页面视觉 token 不得混用。
3. 缩放操作必须幂等，重复调用不得继续放大或缩小控件。
4. 状态变化、页面切换、重新挂载、主题刷新后，视觉尺寸仍保持不变。
5. 页面内容使用 layout、size policy 和 token；固定尺寸仅允许用于明确的图标或协议要求的控件。
