# gamemd.exe 补丁说明书

本文面向制作地图、规则和游戏扩展的开发者，说明启动器会写入
`gamemd.exe` 的补丁。补丁是在启动游戏前安装到本地副本中的静态补丁，
不是运行游戏后由启动器反复改写进程内存的功能。

补丁由 `launcher_lib/core/patch/patch_exe.py` 按 `patch_list` 管理。默认列表为：

```json
["jump", "fix_rng", "ini_auto_loading", "animation_damage_record",
 "fix_invisible", "ai_trigger_modify", "infantry_mobile_deploy",
 "sensor_separation", "ai_ignore_neutral", "ai_superweapon_targeting",
 "animation_infantry_owner", "equivalent_prerequisites", "country_hunter_seeker", "infantry_Shield", "tesla_transport"]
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

### `ai_ignore_neutral`：防止中立单位带走 AI 仇恨

这是**默认启用、可关闭的补丁**，由启动器在下次启动游戏前安装；无需新增单位 INI 字段。
旧配置升级时自动补入一次；之后主动从 `patch_list` 移除即可关闭。

原生及 NPSE 的主要敌人仇恨排序会排除自己、盟友和战败阵营，但遗漏中立阵营。
白色平民、囚徒卡车释放的中立单位或中立地图摆件因此可能以高仇恨占据主要敌人位置。
补丁在排序时排除中立候选，继续选择正常敌对玩家或 AI，而不是将结果简单清空；
同时校验 NPSE 的备用敌人缓存，避免无有效仇恨候选时恢复中立目标。
AI 的自主目标评价入口也会拒绝中立及无所属目标，减少单位被中立摆件吸引。

**中立判定使用所属阵营类型的 `MultiplayPassive=yes`，不使用白色配色、单位名称或
无敌状态。** 正常玩家即使使用白色也不会因此被忽略。若地图把陷阱交给一个正常
参战阵营，该陷阱仍是敌对目标；此补丁不按单位无敌状态改变规则。中立阵营已有单位
只要所属类型正确，无需逐个修改平民或摆件。

仅过滤计算机控制阵营的上述自动决策；人类玩家原有目标评价和手动攻击保持原逻辑。
不将中立单位变成盟友、不改变伤害或碰撞，不禁止地图脚本明确指定中立攻击任务，
也不全局拦截所有受伤反击或强制 SetTarget 调用。已经存在的目标随引擎后续决策更新，
不会通过补丁安装即时遍历清空。

从 `patch_list` 移除后，启动器撤销校验通过的入口，恢复原生行为；保留 `.aineutr`
节供安全重新启用。入口、调用上下文或 payload 不匹配时拒绝写入。支持与默认补丁及
`sensor_separation` 组合使用。不增加对象状态或修改存档布局。

支持当前仓库 NPSE 359 镜像；基础验证使用实际 x86 指令仿真和临时 EXE 副本，覆盖
高仇恨中立目标、正常敌人、人类拥有者、盟友、战败候选、备用缓存、自主选敌及补丁生命周期。
2026-11-21 已补充 Windows 游戏内原生选敌测试，详见 docs/patch-audit-20261121.md。

### `ai_superweapon_targeting`：修正 AI 超武偏爱隐形和潜水目标

这是**默认启用、可关闭的补丁**，旧配置自动补入一次；下次启动前自动安装，
不需要新增规则字段。之后主动从 `patch_list` 移除即可关闭。

已核实当前 EXE 的进攻超武选点逻辑：隐形目标（`CloakState=2`，包括潜艇的
隐形阶段）会将正常价值评分替换为 `0..当前最高评分+10` 的随机数。
这使少量低价值隐形单位也有机会反复超过正常建筑评分；建筑特殊伪装状态也进入
同一异常分支。补丁跳过这段随机替换，保留原本的目标价值与最佳候选比较，
让建筑和正常高价值目标不再被隐形状态的特殊加权压过。

**隐形和潜水状态不再提供额外优先级，但这些单位不会免疫超武。**
高价值隐形单位仍可按正常分数成为目标；不完全排除潜艇、不凭隐形状态清空目标。
目标有效性、敌方筛选和同分候选选择继续使用原生逻辑。该补丁修复的是异常提权，
不新增单位群密度评分，也不保证任何建筑永远优先于所有单位。

覆盖当前原生进攻超武共享选点函数 `0x50CBF0` 的调用者；不改变玩家手动落点、
武器伤害或规则中的正常 AI 价值。其他 DLL 独立实现的超武选点、明确脚本落点以及
非进攻型超武不属于本修复覆盖范围。联机各方应使用相同补丁组合；移除特殊随机评分
也会减少对应分支的随机数消耗。

从 `patch_list` 移除即可撤销经过完整校验的入口，恢复原行为；保留 `.aisw` 节供
重新启用。校验完整 payload、入口和特殊评分分支上下文，不匹配时拒绝写入。
不改变对象大小或存档布局，基础测试在临时 EXE 副本和实际 x86 指令仿真中执行，
2026-11-21 已补充 Windows 游戏内完整超武选点测试，详见 docs/patch-audit-20261121.md。

### `animation_infantry_owner`：修复动画生成步兵的所属问题

**默认启用**。旧配置通过 `default_patch_revision=5` 自动补入一次，之后用户从
`patch_list` 移除即可关闭，关闭选择不会在每次启动时被重置。不需要改单位名称或新增 INI 字段。

#### 囚徒卡车为何与基因突变不同

仓库规则中的 `[YRTRK]`（以及 AI 版 `[YRTRKAI]`）使用 `ReleasePrisoner` 武器，
弹头 `ReleasePrisonerWH` 配置 `AnimList=RELEASEYC1,RELEASEYC2,RELEASEYC3,RELEASEYC4`。
这些动画分别配置 `MakeInfantry=18,19,20,21`，索引规则的 `AnimToInfantry` 列表，
对应 `YC1..YC4`。它是“弹头播放动画，再由动画生成步兵”，**不是 InfDeath=9 的基因突变**。
这里的规则证据位于 `extracted_mix/rulesmd.ini`、`artmd.ini`；这些是分析样本，补丁不修改
它们，也不依赖游戏运行时读取这些临时文件。

真正的突变死亡路径在当前 EXE `0x518A96..0x518AFF` 中已经将攻击者所属
（没有攻击者则用伤害参数 SourceHouse）写入突变动画，因此平时基因突变能保持所属。
弹头动画路径 `0x469C93` 调用动画构造函数，构造函数 `0x421FBC` 将 `Anim.Owner`
初始化为空；该调用点随后没有补写开火方所属。动画最终生成步兵时，`0x424988..0x424A19`
检测到空所属，会查找 `Civilian` 阵营并把它传给步兵类型的 `CreateObject`。
所以玩家看见的“无所属”通常实际是中立平民阵营，并不是完全没有 House 对象。

#### 通用修复与边界

本补丁修复的是**武器弹头直接生成 MakeInfantry 动画时，触发者阵营没有传递给产物**。
在原生构造函数返回后，仅当动画有效、`MakeInfantry>=0`、动画没有明确所属且开火单位
及其所属有效时，写入 `Bullet.Owner->Owner` 到现有 `Anim.Owner`。
不匹配囚徒卡车名称，因此其他使用同一路径的召兵、释放平民等武器也能继承开火方所属，
人类与 AI 均适用；中立阵营开火则仍生成中立单位。兵种、数量、随机动画选择、落点、
伤害、放置及任务分配继续走原生逻辑。

已有明确动画所属不覆盖，普通非 MakeInfantry 弹头动画不改变。没有有效开火单位或
该单位所属为空（例如弹丸落地前来源已被引擎清除）时保留原生回退；本补丁不额外保存
开火时阵营快照，也不保证改变阵营前开火的弹丸保留旧阵营。已有存档中的中立步兵
不会被追溯改属。真正基因突变、地图独立播放动画、动画子动画/拖尾链和其他 DLL
独立生成路径不被本补丁全面接管；不宣称实现 Ares 的 `MakeInfantryOwner=` 配置系统。

只使用原生动画所属字段，不增加对象大小或存档字段。默认 `animation_damage_record`
记录的是伤害来源，不等于设置 `Anim.Owner`；两个补丁可以组合。继承玩家所属后，
这些平民将按正常阵营关系参与 AI 判敌，`ai_ignore_neutral` 不会再将其当作中立忽略。
联机参与者应采用一致补丁组合。

从 `patch_list` 移除后撤销校验通过的 hook，保留 `.mkowner` 节供重新启用。安装前校验
版本、原始入口及原生所属选择上下文，检测完整 payload，原子写入并复核；冲突拒绝写入。
基础测试在临时 EXE 和 Unicorn 中执行真实弹头调用、补丁和原生所属回退/创建参数路径，
覆盖中立基线、来源继承、无来源、非生成动画、明确所属、安装/撤销/重新启用、冲突拒绝、
默认组合及一次性迁移。按用户要求不进行实际游戏测试，也不改写仓库原始 `gamemd.exe`。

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

### `tesla_transport`：磁暴载员射击修复

适用当前 NPSE 2.0 #359。补丁通过 `patch_list` 注册，默认启用；旧配置升级到
`default_patch_revision=9` 时自动补入一次。此后移除 `tesla_transport`，
启动器恢复原始分支，再加入可重新启用。实现为
`launcher_lib/core/patch/tesla_transport.py`。

#### 根因与修复

用户日志 `docs/IE/红堡磁暴坦克IE except.txt` 在 `004C2C19` 写入 `000006DD`，
栈返回 `007357B5`，对应 Unit 析构调用 EBolt 清理。`006FD600` 在坦克
`+0x6DC` 保存电弧，而 `004C2BFA` 因载员的 InLimbo 拒绝在电弧 `+0x20`
保存坦克。电弧到期释放时无法清掉反向引用，红堡被毁并析构乘员时访问已释放电弧。

修复把 VA `004C2BFA` 的 `75 0A` 改为 `90 90`，允许存活 Unit 在 InLimbo
状态建立关联，沿用原生发射点、寿命及双向清理。保留 Unit 类型与 IsAlive 检查，
不新增对象字段或存档数据。校验 PE32、基址、时间戳和创建/到期/析构上下文；
冲突拒绝写入。临时文件复核后原子替换并重算 checksum，无需新增 PE 节。

#### 恢复规则

在实际加载的 rulesmd.ini/地图的**武器段**解除旧限制，不能写在 TTNK 单位段：

```ini
[TankBolt]
FireInTransport=yes
[TankBoltE]
FireInTransport=yes
[SuperTeslaTankBolt]
FireInTransport=yes
[SuperTeslaTankBoltE]
FireInTransport=yes
[AssaultBoltTank]
FireInTransport=yes
```

红堡仍须有 `OpenTopped=yes` 并满足自身载员限制。补丁不强制覆盖 INI。
资源工具 `tools/enable_tesla_transport_resources.py` 可备份并更新指定 MIX，
其他成员逐项验证保持不变。

## 二、新增功能类补丁

### `build_limit_bonus`：建筑增加指定单位建造上限

适用当前 NPSE 2.0 #359。补丁注册在 `patch_list`，默认启用，旧配置
`default_patch_revision=10` 时自动补入一次。之后移除名称可撤销入口，
再次加入可重新启用；不更改原单位类型的全局 BuildLimit。

#### 规则示例

在游戏实际加载的规则（MIX 内 rulesmd.ini 或地图覆盖）中配置：

```ini
[TANY]
BuildLimit=1

[ABC]
BuildLimitBonus.TANY=2
```

`ABC` 须是已存在、已注册的建筑类型；`TANY` 是单位类型 ID，不是显示名。
拥有一座已建成 ABC 时，当前房屋的谭雅上限为 3；两座为 5。
同建筑段可写多个目标，多种建筑对同一目标的加成累加。例如：

```ini
[ABC]
BuildLimitBonus.TANY=2
BuildLimitBonus.BORIS=1
[DEF]
BuildLimitBonus.TANY=1
```

#### 计数与边界

- 有效上限 = 原正数 BuildLimit + 当前所属、存活且在地图上的有效建筑加成。
- 建造中（Construction）和出售中（Selling）不提供加成；不要求供电。
- 出售、摧毁或失去所属后撤回；占领后由新所属获得。已存在的超额单位不会被删除。
- 建筑按座数累加；没有单独最大叠加次数。只接受正整数，缺失/零/负加成忽略。
- 原 BuildLimit=0 或负数保留原生语义，不将终身数量限制转换为当前数量限制。
- 最大结果饱和到 2147483647，防止溢出。保持原生排队、部署关联类型与数量统计。
- 使用原生已加载 Rules INI 查询，不依赖 extracted_mix；不新增对象字段或存档指针。
  修改规则需新开局；跨进程读档及大规模性能尚未实测。

### `country_hunter_seeker`：为子阵营配置 HunterSeeker 猎手单位

2026-11-21 修正：同时覆盖当前 NPSE 的类型 24 释放路径和原类型 13 路径。
读档缓存缺失时从引擎已加载的 Rules INI 恢复国家配置，已通过退出进程后读档验证。地图 INI 没有 `Hunter` 时继承规则中的国家配置；显式 `Hunter=` 清空国家覆盖，回退大阵营。
启动器会校验并升级已安装的旧版 payload，不需要把 INI 导出为散装文件。

**默认启用**，旧用户配置升级时自动加入一次；之后从 `patch_list` 移除即可关闭。
该补丁扩展 `Type=HunterSeeker` 超级武器的猎手单位选择：加载 HouseType 时读取
以该 HouseType ID 为段名的 `Hunter=`，释放猎手时优先使用对应 UnitType；没有配置、
或配置的单位 ID 无效时，继续使用所属大阵营 `[GDI]`、`[Nod]` 或 `[ThirdSide]` 的原生
`Hunter=` 值作为回退。

例如：

```ini
[Nod]
Hunter=YTNK

[Russians]
Hunter=RBOMB

[Asians]
Hunter=STNK

[Siam]
Hunter=STNK
```

把 `Russians`、`Asians`、`Siam` 替换为地图/规则中实际的 HouseType ID；`Hunter=` 的值必须
是有效的 UnitType ID。读取值只采用分号前的第一个 ID（可写成 `Hunter=RBOMB;OTHER`），
并忽略 ID 前后的空格。超武仍需在其超级武器类型配置中设置 `Type=HunterSeeker`。

猎手是否自动寻找并攻击目标，仍由该猎手 UnitType 的 `HunterSeeker=yes/no` 决定；设为
`no` 时保留原生玩家控制行为。要让玩家能直接选择猎手，还需在该单位类型上配置
`Selectable=yes`。本补丁只改变被释放猎手的类型选择，不创建额外单位，也不改变超武冷却。
修改规则后重新启动游戏以重新载入。联机各方应使用相同补丁组合与规则。

安装时校验当前 `gamemd.exe` 的 PE 标识、四个 Hook 原始字节和周围上下文；Ares 源码仅
用于定位/交叉参考，启动器不依赖 Ares。payload 与 Hook 写入本地 `gamemd.exe`，冲突或
不匹配时拒绝修改；从 `patch_list` 移除后恢复校验通过的原始入口。基本行为使用当前
EXE 的 x86 指令仿真及临时 EXE 副本验证，不修改仓库中的原始可执行文件。

### `equivalent_prerequisites`：自定义等效建造条件

也支持原生风格：在 MIX 内规则的 `[General]` 写 `PrerequisiteXXX=A1,A2,A3`，
单位写 `Prerequisite=XXX`，即可让任一成员建筑满足 XXX；不需要额外注册列表。
多组仍按 AND 组合。组名不区分大小写；与 `[GenericPrerequisites]` 同名时后者优先。
成员逗号两侧不加空格。修改后重新开局，联机各方使用相同规则。

**默认启用**。旧配置会通过 `default_patch_revision=6` 自动补入一次；之后从
`patch_list` 移除即可关闭。此补丁扩展原版 `PrerequisitePower`、`PrerequisiteFactory`、
`PrerequisiteBarracks`、`PrerequisiteRadar`、`PrerequisiteTech` 和 `PrerequisiteProc` 六组之外的
等效条件组。规则示例：

```ini
[GenericPrerequisites]
XXX=A1,A2,A3
YYY=B1,B2

[SomeUnit]
Prerequisite=XXX

[AnotherUnit]
Prerequisite=XXX,YYY
```

`Prerequisite=XXX` 中的 XXX 可以由 `A1`、`A2`、`A3` 中任意一个建筑满足；同一条
`Prerequisite` 中用逗号列出的多个条件仍按 AND 处理，因此 `XXX,YYY` 要求 XXX 组与
YYY 组各至少拥有一个成员建筑。建筑名称必须是有效的 BuildingType ID。组成员使用逗号
分隔，逗号两侧不要加空格。自定义组名不区分大小写，且不要与原版六个保留组名重名。

规则中的 `[GenericPrerequisites]` 应在读取 TechnoType prerequisite 时已经合并完成；组按
该 section 的 key 顺序编号，正常规则加载期间解析和检查使用同一顺序。修改规则后需重新启动
游戏以重新载入规则。补丁只扩展普通正向 prerequisite 列表，不改变 `PrerequisiteOverride`、
负 prerequisite 或 Ares 的多列表语义。启动器会针对 NPSE 359 镜像校验入口签名，其他镜像会
拒绝安装。

这类补丁给规则作者增加可配置能力，或改变电脑玩家的行为。除加入
`patch_list` 外，通常还需要在活动规则源中增加字段。规则应放在游戏实际加载的
规则文件中（本项目通常通过 `expandmd99.mix` 提供），不要依赖启动器目录下的
`extracted_mix` 临时文件。

### `sensor_separation`：分离反隐和反潜

这是**默认启用、可关闭的补丁**。旧配置升级时自动补入一次，重新启动启动器安装。
之后主动从 `patch_list` 移除即可关闭。启用后应为需要反潜的单位补写下述声呐字段。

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
大小虚函数仿真验证该字段往返保留，并已完成游戏内保存、退出进程、重新载入验证。旧存档不会自动获得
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
