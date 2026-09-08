# Task A 页面开发指南

## 当前状态

本文描述任务 A 完成后的页面合同。主窗口只负责创建一次 `VisualScale/ThemeMetrics` 并通过 dispatcher 分发；内容页面不再进入主窗口递归缩放器。完整 Windows 多屏验收仍需在目标机器执行。

## 页面与窗口

- 内容实现为 QWidget；不要在页面构造函数里调用窗口级 resize、move 或 setFixedSize。
- 独立展示需要窗口壳；初始窗口大小由壳或宿主决定，不应成为页面最小尺寸。
- 优先继承 ResponsivePage，实现 apply_visual_metrics(metrics) 和 relayout_for_size(size)。已有窗口被拆出 centralWidget 时，PageHostDispatcher(content, controller) 可以临时连接内容与原控制对象。
- dispatcher 归内容根所有，尺寸来自 contentsRect，不来自原窗口或屏幕像素分辨率。

## Metrics 与样式

- 只有宿主读取屏幕并创建 VisualScale/ThemeMetrics；页面消费不可变快照。
- `VisualScale` 保留既有屏幕高度比例基线，`ThemeMetrics` 将其转换为页面 token；这保证视觉基线稳定，但不承诺不同屏幕上的逻辑像素数相同。
- 样式从基准和 metrics 重新生成，禁止读取上一次生成的字号后再乘缩放率。
- apply_control_metrics 的 style_factory 必须返回完整状态样式，包括普通、悬停、按下和禁用状态。工厂接管的控件标记 visualMetricsManaged，旧单控件适配器不再修改它。
- 动态控件必须在创建后使用当前 metrics，或请求所属 dispatcher 刷新；不能只在页面构造期设置一次字号。
- 状态变化应调用同一个样式生成入口；不要重新赋值旧常量 QSS，使当前 metrics 丢失。

## 布局与溢出

- 使用 layout、stretch 和 size policy 分配空间；不要按窗口宽高逐个设置坐标。
- 操作行可以使用 WrappingLayout；标签与输入框需要一起换行时，先组成一个 QWidget 分组。
- 文字换行后必须按 heightForWidth 分配高度，不得只取未换行的 sizeHint。
- 控件默认高度不能小于字体、边框和 padding 的实际内容需求。公共 helper 会在应用样式后检查 minimumSizeHint。
- 长列表、表格和正文放在滚动区；主要操作位于滚动区外。禁止关闭唯一能访问超宽内容的滚动条。
- 地图和图标可以保留比例；不要让媒体的原始像素尺寸决定整个页面的 minimumSize。

## 刷新与生命周期

- set_metrics 会合并刷新请求；页面 resize、show、换父、StyleChange、FontChange、PaletteChange 触发同一个队列。
- apply_visual_metrics 内引发的样式变化由防重入保护处理，不要再启动周期性刷新来补布局。
- 根节点事件不等于所有子控件业务事件。动态增加控件或替换子控件样式后，业务入口仍需请求刷新或直接使用当前 metrics 的样式工厂。
- 宿主可发现 stack 下已注册的 dispatcher；不要为每个新页面追加专用缩放分支。

## 验收

1. 用真实页面构造 UI，在宿主内容区而非物理屏幕尺寸下测试。
2. 验证宽到窄再到宽的变化，控件不重叠、主要操作可见，滚动末项可达。
3. 覆盖长文本、空数据、完整数据、禁用状态、业务状态切换和重复主题刷新。
4. 检查重复 metrics 不累乘 QSS，已迁移控件不被旧适配器二次缩放。
5. offscreen 几何测试只是自动化部分；还需在 Windows 的分辨率/DPI 矩阵中检查字体、资源图片、鼠标点击、切页和跨屏移动。

测试环境：`QT_QPA_PLATFORM=offscreen /data/miniconda3/envs/wa2/bin/python -m pytest -q tests/test_task_a_scaling_inventory.py tests/test_scaling_regression_matrix.py tests/test_page_contract.py tests/test_ui_scaling.py`
