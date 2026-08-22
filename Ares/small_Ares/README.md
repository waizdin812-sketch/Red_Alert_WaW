# small_Ares

## Deterministic match RNG

`small_Ares.dll` can make the game's initial random streams reproducible for
single-player tests. Add these keys under `[Settings]` in `spawn.ini`:

```ini
DeterministicRNG=Yes
DeterministicRNGSeed=123456789
```

`DeterministicRNGSeed` falls back to the existing `[Settings] Seed` when it is
omitted. There is no second "work seed": the value that starts at zero inside
the `Randomizer` constructor is its fixed table-generation loop counter, not a
configurable source of randomness. The launcher writes both keys with
`DeterministicRNG=No` by default, so existing games retain their
normal behavior until the option is enabled manually.

The DLL resolves `spawn.ini` relative to `gamemd.exe`. Win32's profile API does
not reliably treat a bare INI filename as relative to the process working
directory, so passing the executable-relative absolute path is required for
these settings to take effect.

For enabled deterministic matches, the existing battle-frame hook records the
semantic hashes of the Scenario and global Randomizer states at frames 0, 60,
300 and 900 in `small_ares_hook.log`. This reads state only and is used to
compare unattended repeated runs without intercepting the Randomizer methods.

This stabilizes the Scenario and global RNG initialization, including AI
placement decisions and random trigger/production choices that consume those
streams. Save-game loads still restore the complete Scenario RNG state from the
SAV file. The mode cannot make simulations identical when external input,
thread timing, or a different event/order of commands changes the game's call
sequence.

这是一个独立的 Syringe v2 Win32 DLL。开局资金功能使用以下 Hook：

- 目标地址：`0x55AFB3`（`LogicClass::Update`，战场逻辑帧入口）
- 覆盖长度：`6` 字节
- 在 `Unsorted::CurrentFrame == 0` 且玩家指针有效时，将玩家资金设为 `888888`
- 同一局只执行一次；帧计数离开 `0` 后重新武装，下一局回到 `0` 时再次执行
- 非零帧开始的读档不会修改存档资金
- 日志字段：帧号、`HouseClass::Player` 和修改前后资金
- 资金写入成功后，同一次 Hook 会从活动的 `CCINIClass::INI_Rules` 中查找 `[BFRT]`，
  将该段的全部解析字段按 `Key=Value` 写入日志；不存在时会明确记录 `not-found`
- 为防止损坏的链表无限输出，单次最多记录 `256` 个字段，并在结束日志中记录是否截断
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
- 该位置原指令是 `call 0x4CA1A0`；Hook 完成日志和自动装载逻辑后，在回调内调用一次
  `FactoryClass::CompletedProduction()`，然后直接返回下一条指令 `0x4FB650`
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

当前 DLL 原型已将生产入口切换到 `LoadPassengers_ini`。首选配置直接写在运输载具
类型段中；例如 BFRT 自动装载 4 个 E1：

```ini
[BFRT]
AutoLoad=yes
AutoLoadInf=E1,E1,E1,E1
```

`AutoLoadInf` 是逗号分隔的步兵类型 ID 列表，支持混合乘员，最多处理 32 项。
`AutoLoad` 以字符串读取，启用值支持 `yes`、`true`、`on` 和 `1`（不区分大小写）。
DLL 也保留旧的 `[AutoLoad0]` 至 `[AutoLoad31]` 格式作为后备兼容：

```ini
[AutoLoad0]
Transporter=BFRT
Passenger=E1
Count=4
```

`Transporter`、`Passenger` 和 `AutoLoadInf` 均使用 Rules 中的类型 ID（不区分大小写），
`Count` 有效范围在原型中限制为 1 到 32。类型段配置在该单位生产完成时直接读取，
不会因更早生产的其他单位把空配置缓存下来；旧 `[AutoLoadN]` 配置仍只读取并缓存一次。
乘员仍沿用已验证的 `CreateObject -> SetLocation -> Remove -> AddPassenger ->
Transporter -> EnteredOpenTopped` 生命周期。此 DLL 原型用于验证高层语义，不替代
后续对独立 EXE Rules-load Hook、寄存器和栈布局的静态验证。

生产 Hook 必须让被覆盖的原始 CALL 恰好执行一次。不能从 Hook 返回 `0x4FB64B`：该地址
仍由 Syringe Hook 占用，返回那里会在同一帧再次进入回调，直到栈耗尽并以
`0xC0000409` 退出。当前版本采用 Phobos 在同一地址使用的模式：回调末尾调用一次
`FactoryClass::CompletedProduction()`，使其 `bool` 结果留在 `EAX`，然后返回
`0x4FB650`，即原始五字节 CALL 后的下一条指令。

项目使用 `/Gz`（默认 `__stdcall`）编译，而旧版 YRpp 的 `INIClass` 内联跳板依赖默认
成员函数调用约定为 `__thiscall`。直接调用这些跳板会在跳入游戏函数前恢复调用者保存的
`ECX`，导致 `INIClass::ReadString` 收到错误的 `this`。因此自动装载配置通过显式
`__thiscall` 函数指针调用 `INIClass::ReadString`（`0x528A10`）和
`INIClass::ReadInteger`（`0x5276D0`），并直接复用 YRpp/Ares 使用的
`CCINIClass::INI_Rules`（别名地址 `0x887048`），读取游戏已经加载并合并完成的 Rules
INI。读取前仍校验 Rules INI 对象的虚表为 `CCINIClass` 虚表 `0x7E1AF4`。

日志示例：

```text
[SmallAres] UnitProduced frame=1824 id=FORTRESS name=Battle Fortress techno=0x12345678
```

此前位于 `TechnoClass_AI`、`FootClass_AI`、`UnitClass_AI`、
`InfantryClass_Put/Remove` 和 `BuildingClass_AI` 的逐帧调试探针已经移除，
避免随战场对象数量增加而持续降低游戏速度。

此前使用的 `0x531413` 只属于特定加载画面绘制路径，并非所有战局启动
流程都会经过，因此不能作为通用的游戏开始 Hook。
