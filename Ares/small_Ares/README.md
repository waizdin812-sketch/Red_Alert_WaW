# small_Ares

这是一个独立的 Syringe v2 Win32 DLL。开局资金功能使用以下 Hook：

- 目标地址：`0x55AFB3`（`LogicClass::Update`，战场逻辑帧入口）
- 覆盖长度：`6` 字节
- 在 `Unsorted::CurrentFrame == 0` 且玩家指针有效时，将玩家资金设为 `10`
- 同一局只执行一次；帧计数离开 `0` 后重新武装，下一局回到 `0` 时再次执行
- 非零帧开始的读档不会修改存档资金
- 日志字段：帧号、`HouseClass::Player` 和修改前后资金
- 日志文件：游戏当前运行目录下的 `small_ares_hook.log`
- Hook 使用 Syringe 的 `DWORD __cdecl Hook(REGISTERS*)` 调用约定，并返回 `0` 继续执行原始代码
- 写入资金前通过 `VirtualQuery` 验证目标内存页已提交且可写

地址来源是 `launcher_lib/utils/jizhiduqu3.py` 的 `get_money()`：
`base + 0x683D4C -> player + 0x30C`。

构建：在本目录运行 `build.bat`，产物为 `bin\Release\small_Ares.dll`。

使用时不要与完整 `Ares.dll` 同时放入 Syringe 扫描目录，否则两个插件都会加载；只保留 `small_Ares.dll`（以及需要的 CnCNet-Spawner DLL）。

`0x55AFB3` 已对当前根目录的 `gamemd.exe` 验证：PE 时间戳为
`0x3BDF544E`，该地址原始 6 字节为 `8B 15 40 CD AB 00`，是一条完整的
`mov edx, dword ptr [0xABCD40]` 指令。Ares 源码也在同地址以 6 字节长度定义
`LogicClass_Update` Hook。

此前使用的 `0x531413` 只属于特定加载画面绘制路径，并非所有战局启动
流程都会经过，因此不能作为通用的游戏开始 Hook。