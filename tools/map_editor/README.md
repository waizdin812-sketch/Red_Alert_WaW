# 启动器内嵌地图编辑器

基于 World-Altering Editor 1.9.9.1 的 YR 分支，固定源码提交
6d8c4bf2044982980d165f8640b4093869f7788a。上游地址：
https://github.com/CnCNet/WorldAlteringEditor

## 构建与分发

安装 .NET 8 SDK 后，在仓库根目录运行：

    python tools/map_editor/build.py

构建生成游戏根目录下的 .temp/MapEditor/，分发时保持这个相对路径。
组件为 Windows x64 自包含发布，不要求玩家另外安装 .NET。
.temp/MapEditor/ 是启动器地图编辑功能依赖的运行组件，需要随仓库提交和分发。
.temp/ 内的其他临时文件以及编辑器运行日志不提交 Git。
可通过 --dotnet、--work、--source、--release 指定 SDK、临时目录、已有源码仓库和发布包。
发布包使用固定 SHA-256 校验；C# 从固定源码重新编译，使用该版本官方编译的着色器。

WAE 采用 GPL-3.0-or-later。分发目录保留 COPYING、LICENSE.txt 和
corresponding-source.zip（包含本次编辑器修改的完整对应源码）。
第三方组件许可证随原始发行包保留。不要删除这些文件。

## 交互与生命周期

- 指挥中心新增“地图编辑器”，复用启动器现有顶栏和返回按钮。
- 单人游戏地图列表右键显示白色菜单“用地图编辑器打开”，使用被点击的地图。
- MIX 地图在后台导出到 maps/Custom/<地图名>_edit.yrm；冲突时递增编号，
  不覆盖此前的编辑。本地地图打开原文件。原始 MIX 不修改。
- 仅点击入口后创建页面、读取地图和启动进程，主程序启动时不导入编辑器模块、
  不预载 .NET、不启动后台轮询。
- 编辑器启动时通过环境变量接收父窗口、父进程和游戏路径，窗口嵌入前不显示独立界面。
- 离开页面立即异步终止本次拥有的编辑器进程；不会等待退出阻塞启动器。
  关闭启动器也清理；编辑器自行检测父窗口/进程消失。
- 返回将结束编辑器，未保存内容会丢失，请先在编辑器内保存。

## 验证

    QT_QPA_PLATFORM=offscreen python -m pytest -q tests/test_map_editor.py

可直接执行上游原始 MIX 解析器，检查当前安装素材，不需要图形界面：

    dotnet run --project tools/map_editor/check_mix.csproj -p:WaeSource=<构建目录>/source -- <游戏目录>

本次使用该解析器读取了 expandmd99/98/96/95/94、langmd、language、ra2md、ra2，
并读取验证 rulesmd.ini、artmd.ini、ra2md.csf 和部分嵌套 MIX。

Windows 实机验收：从两个入口进入、地图自动载入、缩放和中文输入、键盘鼠标焦点、
任务栏无独立窗口、顶栏返回后进程消失、反复进入退出、未使用编辑器时性能不变。
Linux 的自动测试和交叉编译不能替代这些 Windows 图形验收。
