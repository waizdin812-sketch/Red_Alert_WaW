# small_Ares

这是一个独立的 Syringe v2 Win32 DLL。开局资金功能使用以下 Hook：

- 目标地址：`0x55AFB3`（`LogicClass::Update`，战场逻辑帧入口）
- 覆盖长度：`6` 字节
- 在 `Unsorted::CurrentFrame == 0` 且玩家指针有效时，将玩家资金设为 `888888`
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

单位日志改用低频的生产完成事件：

- `0x4FB64B` `HouseClass_UnitFromFactory`，刚完成生产的 `TechnoClass` 在 `ESI`
  且对应的 `FactoryClass` 在 `EBX`
- 该位置原指令是 `call 0x4CA1A0`；Hook 显式调用
  `FactoryClass::CompletedProduction()` 并返回 `0x4FB650`，保留原游戏流程
- 仅记录 `Owner == HouseClass::Player` 的单位，AI 和其他玩家的单位不会写入
- `TechnoClass::Owner` 使用 YRpp 1.001 布局偏移 `0x21C`
- 每个单位生产完成时写入一次 `UnitProduced`，包含帧号、INI `ID`、内部
  `Name` 和对象地址
- 每次入口命中还写入 `UnitProducedProbe`，记录寄存器对象、玩家、Owner、
  Type 和过滤结果，用于区分 Hook 未命中与对象识别失败
- 该入口覆盖正常生产完成的步兵、载具和飞机；建筑放置不经过此入口
- 当本地玩家生产出的单位 `ID` 为 `BFRT` 时，完成原始生产后立即创建 4 个
  `E1` 并直接写入 BFRT 的乘客链；步兵先 `Remove()`，所以 BFRT 第一次进入
  游戏逻辑时已经是满载，不会出现 4 个步兵先出现在地图上再自行进入的阶段
- 该单用途实现的核心函数命名为 `LoadPassengers_simple_fortress_e1`，其专用类型
  查找辅助函数为 `FindInfantryType_simple_fortress_e1`；`simple_fortress_e1`
  后缀明确表示它只针对要塞 `BFRT`，且只装载 `E1`，不是通用运输载具框架
- BFRT 装载结果写入 `BFRTPassengers`，包含成功数量和失败原因；容量不足、
  找不到 `E1` 或创建失败都会停止继续装载

日志示例：

```text
[SmallAres] UnitProduced frame=1824 id=FORTRESS name=Battle Fortress techno=0x12345678
```

此前位于 `TechnoClass_AI`、`FootClass_AI`、`UnitClass_AI`、
`InfantryClass_Put/Remove` 和 `BuildingClass_AI` 的逐帧调试探针已经移除，
避免随战场对象数量增加而持续降低游戏速度。

此前使用的 `0x531413` 只属于特定加载画面绘制路径，并非所有战局启动
流程都会经过，因此不能作为通用的游戏开始 Hook。