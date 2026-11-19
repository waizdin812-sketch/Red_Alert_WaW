# gamemd.exe 补丁说明书

本文面向制作地图、规则和游戏扩展的开发者，说明启动器会写入
`gamemd.exe` 的补丁。补丁是在启动游戏前安装到本地副本中的静态补丁，
不是运行游戏后由启动器反复改写进程内存的功能。

补丁由 `launcher_lib/core/patch/patch_exe.py` 按 `patch_list` 管理。默认列表为：

```json
["jump", "fix_rng", "ini_auto_loading", "animation_damage_record",
 "fix_invisible", "ai_trigger_modify", "infantry_mobile_deploy"]
```

如需修改列表，在启动器用户配置中设置 `patch_list`。补丁名必须使用下表中的
内部名称；未知名称会使本次补丁处理失败。启动器会校验原始字节、避免重复安装，
并在写入后复核文件。`animation_damage_record` 与 `animation_repair` 不能同时启用。

## 一、修复类补丁

这类补丁主要修正原版引擎在特定场景下的错误、残留状态、联机/动画归属问题，或直接
调整引擎内置行为。它们不要求地图作者增加新的 INI 字段；保持默认启用即可。
通常不需要地图作者在 INI 中增加配置；保持默认启用即可。

### `jump`：跳过启动菜单

跳过原版菜单/启动流程，让启动器可以直接进入指定的单人、联机或战役流程。
它只改变启动路径，不新增规则字段，也不改变单位、武器或地图逻辑。

地图作者不需要做任何配合。只有在调试原版菜单流程时，才可从 `patch_list` 中移除
`jump`。

### `fix_invisible`：修复隐形单位传感器残留

修正隐形/传感器逻辑在添加、移除传感器格时的状态保存问题，避免单位移动、显隐或
读档后留下错误的传感器格，从而造成画面或联机状态不一致。补丁使用对象中原本未使用
的字段保存标记，不改变对象大小和存档格式。

地图作者不需要增加 INI 字段。若规则依赖隐形单位、传感器或读档，建议保留该补丁。

### `animation_damage_record`：修复动画/辐射伤害归属

为延迟结算的动画伤害、辐射伤害和相关经验结算保存原始开火单位及其所属房屋，
使伤害不会因动画延迟、对象重用或单位死亡而错误归到其他对象。补丁仍使用引擎原有
伤害、死亡和经验流程。

这是默认启用的修复版本。它与旧的 `animation_repair` 互斥；二者只能选一个。
地图作者不需要增加 INI 字段。

### `animation_repair`：旧版动画归属修复

这是另一套针对 NPSE 359 的动画归属修复实现，在动画对象中记录开火单位 ID 和房屋
索引，覆盖影响、拖尾、伤害和 CRC 的路径。它属于兼容/实验用途，不在默认列表中。

只有在需要复现旧版动画归属行为、并确认目标 `gamemd.exe` 与 NPSE 359 镜像匹配时才
启用。启用时必须从 `patch_list` 移除 `animation_damage_record`。

### `ai_trigger_modify`：电脑玩家行为修复

改善遭受攻击后的撤退、队伍重组、主动选目标和射程相关行为，作用范围是遭电脑房屋
控制的地面车辆和步兵。原版武器、移动和伤害处理仍由引擎执行；它不修改生产规则，
也不新增 INI 字段。

地图作者不需要做任何配合。保留 `ai_trigger_modify`（默认已启用）即可在遭遇战/电脑
对手地图中使用改进后的行为；它面向遭遇战逻辑，不应据此假设战役脚本或联机对手会
获得完全相同的 AI 行为。

## 二、新增功能类补丁

这类补丁给规则作者增加可配置能力，或改变电脑玩家的行为。除加入
`patch_list` 外，通常还需要在活动规则源中增加字段。规则应放在游戏实际加载的
规则文件中（本项目通常通过 `expandmd99.mix` 提供），不要依赖启动器目录下的
`extracted_mix` 临时文件。

### `sensor_separation`：分离反隐和反潜

这是**可选补丁，不在默认列表中**。在用户配置现有的 `patch_list` 中追加
`"sensor_separation"`，重新启动启动器安装。保留列表中仍需启用的其他补丁。

当前仓库 NPSE 镜像的反隐与潜艇探测共用 SensorsSight 维护的地图格传感器计数；
Sensors=yes 还参与邻近单位强制显形。已通过当前 EXE 的实际 x86 指令仿真验证
同一计数对 Underwater=no/yes 的查询结果相同，所以只增加 INI 别名不能完成分离。
船舶 locomotor 的原生视觉槽也已核实：返回 0 后由 Foot 入口回退到上述视觉查询，
并已使用原生虚表执行正反声呐用例。

启用后，非水下目标保留原版 Sensors/SensorsSight 逻辑；类型为 Underwater=yes 的
目标改用独立声呐探测。补丁分流视觉、选敌、火控相关的传感器查询和邻近强制显形路径。
正常浮出、开火显形、所属房屋和原版可见性例外仍由引擎处理；攻击水下目标的武器能力
仍需按原规则配置。

在**探测者的单位类型段**中配置：

```ini
[ANTI_CLOAK]
Sensors=yes
SensorsSight=6
Sonar=no

[ANTI_SUB]
Sensors=no
SensorsSight=0
Sonar=yes
SonarSight=8

[BOTH]
Sensors=yes
SensorsSight=6
Sonar=yes
SonarSight=8
```

- Sonar：布尔开关，使用引擎原生 INI 布尔解析，缺省 no。
- SonarSight：反潜半径，单位为格，有效值 1..255，缺省 0；非正数或大于 255 时关闭。
- 两项必须同时有效。不回退到 Sensors/SensorsSight；仅保留旧字段的单位不再提供反潜。
- 同一房屋的声呐单位共享覆盖。采用严格圆形距离，恰好在半径圆周上的格不计入。
  死亡、离图、运输中的单位不提供声呐；查询使用当前坐标和所属房屋，不维护额外格计数。

**迁移注意：**为所有应当反潜的单位明确补写 Sonar=yes 和 SonarSight。
通道按目标类型的 Underwater=yes 区分，不按颜色或当前 Z 坐标猜测。
邻近强制显形只检查该邻近单位自身的 Sonar/SonarSight；不能借用同阵营其他
单位的声呐覆盖来强制显形。普通可见性查询仍使用本阵营全部有效声呐的覆盖。

补丁不改变对象大小和存档格式；类型对齐 DWORD +0xDF4 保存带标记的声呐半径，
构造清零、规则加载初始化；已用原生基础类型流的保存/读取函数和 InfantryType
大小虚函数仿真验证该字段往返保留，但完整游戏内保存/恢复尚待实测。旧存档不会自动获得
新增声呐配置，应重新开局。联机参与者必须使用相同补丁和相同规则。

从 patch_list 移除后，启动器撤销自己校验通过的入口，恢复共用传感器行为；
保留 .sonar 节以便安全重新启用，不删除其他补丁。支持与 fix_invisible 共同安装。
入口或 payload 损坏时拒绝重写，请恢复匹配镜像后重试。

当前验证范围是仓库 NPSE 359 镜像的 x86 CPU 仿真和临时副本补丁测试；尚未完成
实际游戏的新局、读档、联机和大规模单位性能验收。声呐查询遍历原生单位数组，
密集海战需额外实测。改变传感器路径或占用上述类型字段的其他 DLL 不属于已验证组合。
源码为 sensor_separation.c，构建入口为 tools/build_sensor_separation.py；启动器直接
使用随附 payload，用户无需安装编译器。

实机验收步骤和预期矩阵见
[sensor-separation-runtime-validation.md](../../../docs/superpowers/plans/sensor-separation-runtime-validation.md)。

### `ini_auto_loading`：按单位配置自动加载附加 INI

为运输单位增加自动装载乘员的规则字段：`AutoLoad` 是布尔开关，
`AutoLoadInf` 是逗号分隔的步兵类型 ID 列表。运输单位生产完成时，补丁会按列表
自动装入指定步兵，适合制作带初始乘员的运输车、载具或空投单位。

示例：

```ini
[MYTANK]
AutoLoad=yes
AutoLoadInf=E1,E1,SHK
```

`AutoLoad` 支持 `yes`、`true`、`on` 和 `1`（不区分大小写）；其他值视为关闭。
`AutoLoadInf` 中的每一项都应是 `InfantryTypes` 中存在的类型 ID，按书写顺序装入；
例如上例会尝试装入两名 `E1` 和一名 `SHK`。列表中的空项、未知类型或超过补丁容量的
项目不会变成有效乘员。

启用步骤：

1. 将 `ini_auto_loading` 加入 `patch_list`（默认已启用）。
2. 在运输单位对应的规则段中加入上述字段，并确认步兵 ID 已列入 `InfantryTypes`。
3. 用实际生产、部署、损坏和多人场景验证自动装载结果。

该补丁只支持启动器验证过的 NPSE 357/359 PE 镜像；升级或替换 `gamemd.exe` 后需要
重新由启动器安装并复核。它不是通用的附加 INI 文件加载器，不能把 `AutoLoad` 当作
文件名字段使用。

### `fix_rng`：可复现的对局随机种子

允许制作者通过游戏目录下的 `spawn.ini` 指定随机种子，使测试、录像复现和联机问题
定位使用同一随机序列。补丁读取 `[Settings]`：

```ini
[Settings]
DeterministicRNG=Yes
DeterministicRNGSeed=123456
```

也兼容 `Seed` 键作为后备：

```ini
[Settings]
DeterministicRNG=Yes
Seed=123456
```

种子缺失或无法解析时使用正常引擎随机初始化。使用完毕后删除这些键或将
`DeterministicRNG=No`，即可恢复普通随机对局。该补丁默认启用，但它只影响随机数初始化，
不会把所有非随机因素变成确定结果。

### `infantry_mobile_deploy`：步兵部署后的类型切换

为步兵增加 `MobileDeploy.TransformTo` 字段。部署时保留同一个 InfantryClass 对象的
地址、对象 ID、所属房屋和经验，只切换到目标步兵类型；生命值按最大生命值比例换算，
武器、FLH、行走和开火序列来自新类型。它不会自动增加可生产单位，也不会创建/删除
新的步兵对象。

示例（双向切换）：

```ini
[E1]
Deployer=yes
MobileDeploy.TransformTo=SHK

[SHK]
Deployer=yes
MobileDeploy.TransformTo=E1
```

启用步骤：

1. 确认目标 ID 已存在于 `InfantryTypes`，并使用该阵营实际使用的 ID（例如某些规则
   使用 `AE1` 而不是 `E1`）。
2. 在源步兵和目标步兵段写入 `MobileDeploy.TransformTo`。
3. 将 `infantry_mobile_deploy` 保留在 `patch_list`（默认已启用）。

不写该字段时，单位保持原版部署行为。多个类型可以互相指向，组成更长的切换链。

### `infantry_Shield`：步兵护盾（实验功能）

为步兵增加一次性护盾。护盾在单位生命值降到阈值时触发，吸收指定伤害；护盾耗尽后
不再恢复，治疗也不会补充护盾。该补丁当前不是默认补丁，且仍属于原型功能，未完成
普通部署前所需的所有存档、联机、投射物和视觉验证。

规则字段：

```ini
[E1]
InfantryShield.Enabled=1
InfantryShield.TriggerPercent=40
InfantryShield.Capacity=100
```

`TriggerPercent` 为触发时的生命百分比，`Capacity` 为护盾点数；默认值分别为 40 和
100。`Enabled=0` 可对单个步兵关闭。

启用步骤：仅在隔离测试环境中将 `infantry_Shield` 加入 `patch_list`，准备补丁需要的
动画资源并验证目标镜像。不要把它作为正式联机规则的默认依赖。

## 发布和维护建议

- 地图作者应把所需补丁名称和规则字段写入自己的发布说明，并在干净的目标版本上测试。
- 补丁按目标 `gamemd.exe` 的字节签名安装；版本不匹配时启动器应拒绝写入，不要强行跳过校验。
- 修改 `patch_list` 后重新启动一次启动器，让它完成安装、复核和配置保存。
- 若需要恢复原版，移除对应名称后重新启动；对可逆补丁，启动器会撤销自己的入口修改，
  其他补丁节不会被盲目删除。
