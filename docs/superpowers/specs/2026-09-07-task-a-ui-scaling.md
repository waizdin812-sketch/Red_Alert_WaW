# Task A UI Scaling Specification

## Goal

在不同分辨率、系统缩放率和可用窗口尺寸下，页面始终保持清晰、完整、不重叠、不裁剪。控件拥有统一的默认视觉尺度；空间不足时由响应式布局通过压缩、换行、滚动或折叠来适应。

## Core Model

```text
VisualScale + ThemeMetrics -> 默认字体、按钮、图标、边距、间距和圆角
Responsive layout -> 在可用空间内排列；不足时压缩、换行、滚动或折叠
```

`VisualScale` 只把屏幕环境转换成视觉 token，不递归修改页面几何。页面位置和剩余空间由 Qt layout、`QSizePolicy`、`QScrollArea`、`QSplitter` 和页面级断点策略决定。

## Scope

- 多人大厅、多人房间、单人游戏、战绩系统、奖励系统、数据库、全局数据。
- 已验证的主界面、今日推荐、运行设置、检查更新和游戏说明必须保持现有视觉基准。
- 所有嵌入页面必须是页面 `QWidget`；独立窗口只作为可选外壳。
- 验证 `1920x1080`、`2560x1080`、`2560x1440`、`3840x2160` 和 100%-200% DPI 组合。

## Keep from Existing Code

- 已验证页面的基准字体、按钮高度和屏幕高度比例。
- Qt High DPI 的 logical pixel 处理边界。
- 现有业务信号、页面数据加载和页面切换行为。
- 迁移期间的旧适配器兼容入口。

## Retire Gradually

- 递归修改所有子控件的 fixed/minimum/maximum geometry。
- 用正则重写完整 QSS 改变页面几何。
- 同一页面混用屏幕高度、窗口宽度、全局 `SCALE_FACTOR` 和独立 QSS 缩放。
- 把独立窗口的 `resize/move/setFixedSize/minimumSize` 带入嵌入页面。

## Responsive Rules

1. 每个页面定义默认视觉尺寸和可接受的最小视觉尺寸。
2. 默认尺寸由 `ThemeMetrics` 生成；控件位置由 layout 决定。
3. 常规布局不得使用绝对坐标。
4. 水平空间不足时，操作栏换行或分行，输入框优先收缩。
5. 垂直空间不足时，内容区滚动，标题和主要操作保持可见。
6. 文本控件允许换行或 `Preferred/MinimumExpanding`，不得用固定高度裁剪文字。
7. 图标、地图预览等必须保持比例的资源才允许固定比例约束。
8. resize、DPI、主题、重新挂载和状态变化都通过同一个页面刷新入口。

## Required Invariants

1. logical pixels 与 device pixel ratio 只转换一次。
2. 缩放和布局刷新必须幂等，不得累乘。
3. 空间不足时页面必须压缩、换行、滚动或折叠，不能重叠或裁剪。
4. 页面内容不读取屏幕 DPI；只有宿主创建 `VisualScale`。
5. 新页面不需要增加 `WAWlauncher.py` 页面专用缩放分支。

## Non-goals

- 不承诺不同实体显示器上的真实毫米尺寸完全相同；目标是稳定的视觉比例和可用布局。
- 第一阶段不重做主题、网络协议或业务逻辑。
