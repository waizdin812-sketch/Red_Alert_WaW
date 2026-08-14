# small_Ares

这是一个独立的 Syringe v2 Win32 DLL，仅声明一条 Hook：

- 目标地址：`0x52CAE9`
- 覆盖长度：`5` 字节
- 进入游戏初始化回调时，读取 `[0x00683D4C]` 得到玩家对象指针
- 将 `[玩家对象 + 0x30C]` 写为 `10`
- Hook 使用 Syringe 的 `DWORD __cdecl Hook(REGISTERS*)` 调用约定，并返回 `0` 继续执行原始代码
- 写入前通过 `VirtualQuery` 验证目标内存页已提交且可写

地址来源是 `launcher_lib/utils/jizhiduqu3.py` 的 `get_money()`：
`base + 0x683D4C -> player + 0x30C`。

构建：在本目录运行 `build.bat`，产物为 `bin\Release\small_Ares.dll`。

使用时不要与完整 `Ares.dll` 同时放入 Syringe 扫描目录，否则两个插件都会加载；只保留 `small_Ares.dll`（以及需要的 CnCNet-Spawner DLL）。

注意：`0x52CAE9` 是从当前 Ares 源码沿用的 PostGameInit Hook 地址。你的 `gamemd.exe` 是修改版，若该位置的代码布局已变化，Syringe 可能仍显示 Hook 添加成功，但运行时可能崩溃或不执行写入；这需要用实际目标 exe 验证。