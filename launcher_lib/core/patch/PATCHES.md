# gamemd.exe #5901功能新增与说明

本文面向地图与规则作者，仅介绍功能效果、INI 配置方式及使用限制。
所有示例应写入游戏实际加载的规则文件或地图覆盖规则中；随机种子配置单独写入游戏目录的 spawn.ini。修改规则后建议重新开局，联机各方应使用一致的功能版本与规则。

## 一、修复与行为调整

大部分修复在启用补丁后直接生效。以下两项动画所属功能还需要在开火单位的规则段中单独开启。

### 跳过启动菜单

跳过原版菜单流程，直接进入启动器指定的单人、联机或战役流程。不改变单位、武器或地图规则，无需新增 INI 字段。

### 隐形单位传感器残留修复

避免单位移动、显隐或读档后留下错误的传感器覆盖，减少由此造成的画面或联机状态不一致。

### AI 忽略中立目标

AI 在主要敌人排序和自主选敌时排除中立及无所属目标，避免平民、中立摆件等带走仇恨，继续选择正常敌对玩家或 AI。

中立判定依据所属阵营类型的字段：

```ini
[Civilian]
MultiplayPassive=yes
```

以上段名仅作示例，应使用实际所属阵营类型 ID。判定不依据白色配色、单位名称或无敌状态，正常玩家使用白色不会因此被忽略。

该功能不改变阵营关系、伤害或碰撞，不影响玩家手动攻击，也不禁止地图脚本明确指定的攻击任务。已有目标随 AI 后续决策更新；不保证拦截所有受伤反击或强制指定目标的行为。

### AI 超级武器选点修复

修正进攻型超级武器对隐形、潜水及特殊伪装目标的异常随机加权，使目标按正常价值参与比较。无需新增 INI 字段。

隐形或潜水不再额外提高优先级，但也不会使单位免疫超武。高价值隐形单位仍可能成为目标；不保证建筑始终优先于单位，也不新增单位群密度评分。

不改变玩家手动落点、武器伤害、明确脚本落点或非进攻型超武；其他扩展独立实现的选点逻辑不保证适用。

### 动画生成步兵的所属修复

启用 `animation_infantry_owner` 补丁后，在 `rulesmd.ini` 的**开火单位段**写入下列字段。请将示例段名换为实际单位 ID。

```ini
[YOURUNIT]
AnimationInfantryOwner=true
```

省略字段或填写 `false` 时沿用原版流程，未指定所属的动画仍由游戏选择生成步兵的阵营（通常为平民）。设为 `true` 时，武器弹头直接播放带 MakeInfantry 的动画，才会将有效开火单位的所属赋给该动画。使用同一武器的其他单位各自读取自己的字段。

典型用法是弹头通过 AnimList 播放动画，动画用 MakeInfantry 索引规则中的 AnimToInfantry 列表。囚徒卡车释放平民属于这一路径，与 InfDeath=9 的基因突变不同。

已有明确动画所属不会被覆盖。没有有效开火单位或所属时保留原有回退行为；已生成的中立步兵不会追溯改属。地图独立动画、子动画、拖尾和其他扩展独立生成的步兵不保证适用。

生成兵种、数量和落点继续采用原规则。继承玩家所属的步兵按正常阵营关系参与 AI 判敌。

### 动画与辐射伤害归属修复

启用 `animation_damage_record` 补丁后，在 `rulesmd.ini` 的开火单位段设置。它与生成步兵的开关相互独立，可只启用其中一项。

```ini
[YOURUNIT]
AnimationDamageRecord=true
```

省略字段或填写 `false` 时，动画、弹跳及辐射的延迟伤害使用游戏原有来源参数，原本无所属的伤害仍无所属。设为 `true` 时，开火时记录来源，延迟命中时仍存活的来源单位可按原规则得到击杀经验。来源单位已死亡时只保留原阵营，其他单位不会代领经验。补丁不根据武器、弹头或动画段的同名字段开启功能。

修改后请重新开局。新版忽略旧版补丁保存在弹体、动画和辐射中的伤害归属标记。已经生成的步兵和游戏已明确指定的阵营保持原有归属。

旧兼容补丁 `animation_repair` 单独用于复现旧行为，与以上两项补丁均互斥。启动器的 `patch_list` 需包含对应补丁名，单写单位字段不会安装补丁。

### 电脑玩家行为修复

改善电脑控制的地面车辆和步兵在受击撤退、队伍重组、自主选敌和射程判断方面的行为。不改变生产规则，无需新增字段。主要面向遭遇战，不保证战役脚本具有相同行为。

### 磁暴载员射击修复

修复磁暴单位作为乘员开火后，载具或乘员销毁时可能发生的崩溃。适用 NPSE 2.0 #359。

在实际使用的武器段中允许载员射击，不能把该字段写在坦克单位段：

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

载具仍需设置 OpenTopped=yes，并满足自身载员限制。功能不会自动覆盖现有 INI 配置。

### 心灵探测线绘制保护（004C0CCF）

在启动器配置的 `patch_list` 中加入 `psychic_sensor_line_guard` 启用，移除该项后由启动器恢复原指令。适用于通过签名校验的 NPSE 2.0 #359 游戏镜像，无需新增游戏规则字段。

历史记录的直接故障是 `DSurface` 绘制虚线时，从 ABuffer 读取了不可访问的 16 位像素。函数先按屏幕坐标取得环形缓冲区像素地址，再按线条斜率逐步推进，`EAX` 在循环中持续变化。日志能定位出错的读取与绘制路径，无法确定早期版本中是缓冲区生命周期还是坐标与绕回运算将地址带出了有效范围。

斜线循环中，纵向步长为负时，原代码在横向前进一个像素后只检查下界。从环形缓冲区的最后一个 WORD 向右一步，地址会等于不可读的上界。虚线图案还可能让后续几步继续前进后才读取像素，这与历史地址多落在页边界及其后 2–6 字节的现象相符。指令模拟已重现这个缺口，历史记录没有保存 ABuffer 上界，因此该解释仍需实局观测确认。

补丁补齐负纵向步长分支的上界绕回，使有效虚线继续绘制。它也检查初始像素和 ABuffer 内存范围。斜线循环若仍遇到异常地址，则结束该条线并按原路径解锁绘制面。旧版保护可通过启动器原位升级。

已用指令模拟验证正常像素、越界像素、缓冲区不可读和锁定失败分支，并在测试副本中验证安装、停用和重新启用。使用指定的窗口化 `ddraw.ini` 启动游戏后运行 15 秒，期间未生成新 IE。实局复现仍待验证。后续可在有尤里探测线、同时跨越视口边缘的对局中记录裁剪后的端点、ABuffer 起止地址和逐像素地址，并比较补丁启用前后的表现。

### 失效 AI 候选状态保护

归档中的 `00C29BFD` 与 `00C29C09` 记录落在 NPSE 2.0 的速度表取值 trampoline。`00C29BFD` 以内联表读取索引 0–10，`00C29C09` 通过对象偏移 `0x1FC` 取扩展表并读取更大索引。多份记录的 `edx=1/2`，访问地址相应为 `0xA1/0xA2` 或 `0x1FE`，证明候选对象传入的是小整数而非有效对象指针。其他记录中的有效地址异常且栈仍经过 `006F7CC4`、`006F8C05`、`006F9445`、`006F97D3`、`006FA6E2`，指向 AI 候选评估链上的失效对象/状态。

`0041BDE8` 是 12 字节坐标拷贝，日志中目的地址为 `1`，返回路径在 `006F7CD5`，与相同评估函数一致。`19DC9BC1` 是堆地址形式的 EIP，随后从 `FFFFFFFF` 读失败，符合被破坏或释放对象的间接调用表现。它们支持“AI 仍在评估已失效候选单位”的共同根因，但不能仅凭 dump 判断最初的释放/移除竞态发生在哪个对象生命周期入口。

AI 卖出 IE 与海战顽固 IE 的共同原因是 AI 候选评估期间继续访问已失效或无效的单位状态。卖出、投降、被摧毁等过程会拆除单位并释放其对象或武器扩展数据；AI 的候选/武器查询若仍持有旧引用，就可能把小整数（崩溃记录中的 `1/2`）当对象指针，分别在速度表读取、坐标拷贝或间接调用处崩溃。速度表 trampoline 还存在负索引问题：原生有符号 `jg` 会让负值走内联表分支，形成越界读取。崩溃地址、寄存器和调用栈支持这些故障位于同一候选评估链，但 dump 本身不能确定最初哪个对象生命周期入口留下了悬空引用。

海战中更容易观察到这类 IE，可能与水面单位及其武器/目标状态的候选筛选更复杂有关。海军单位依赖可航行区域、射程和速度等条件寻找目标，目标被摧毁或不可达后，候选集合和有效性会频繁变化；若 AI 同时评估大量舰船，旧候选状态被再次访问的机会也会增加。陆战 AI 同样可能遇到单位销毁与候选更新交错，所以并非完全没有风险；陆地目标和通路通常更连续，候选变化较少触及水域可达性与舰船专属武器状态，触发概率因而较低。这是基于调用链和游戏对象行为的机制解释，并非日志已经证明的单一海战专属根因。

统一补丁 ID 为 `stale_ai_candidate_guard`，替代旧 ID `ai_sell_ie_guard`。四个速度表入口先拒绝负索引，再沿用原扩展索引语义；失效对象、无效索引或空扩展表对本次阈值比较贡献零倍率，保留正常 AI 卖出与合法查表行为。旧配置名称会在加载和默认补丁迁移时映射到新 ID，已安装的旧 patch payload 可原位升级。

## 二、新增 INI 配置功能

以下功能需修改INI才能生效

### 建筑增加指定单位的建造上限

在建筑类型段使用 BuildLimitBonus.单位ID，为当前所属阵营增加指定单位的建造上限：

```ini
[TANY]
BuildLimit=1

[ABC]
BuildLimitBonus.TANY=2
BuildLimitBonus.BORIS=1

[DEF]
BuildLimitBonus.TANY=1
```

ABC、DEF 必须是已经注册的建筑类型，TANY、BORIS 是单位类型 ID，不是显示名称。拥有一座有效 ABC 时，谭雅上限从 1 增至 3；两座增至 5。不同建筑对同一目标的加成可以累加。

- 有效上限为原正数 BuildLimit 加上当前所属、存活且在地图上的有效建筑加成。
- 建造中、出售中的建筑不提供加成；不要求供电。
- 出售、摧毁或失去所属后撤回加成，占领后由新所属获得。超额单位不会被删除。
- 建筑按座数累加，没有单独的最大叠加次数。加成只接受正整数，缺失、零或负数忽略。
- BuildLimit=0 或负数保留原有语义，不转换为普通当前数量上限。
- 最终上限不超过 2147483647，保留原有排队、部署关联类型与数量统计。
- 修改规则需重新开局。跨进程读档和大规模性能尚未实测。

### 子阵营的猎手单位

为子阵营单独设置 Hunter，覆盖所属大阵营的默认猎手类型：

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

使用实际的阵营类型 ID，Hunter 的值必须是有效车辆类型 ID。缺失或无效时回退到所属大阵营 GDI、Nod 或 ThirdSide 的 Hunter。

- 地图未写 Hunter 时继承规则配置；显式 Hunter= 清空子阵营覆盖，回退大阵营。
- 只采用分号前的第一个 ID，并忽略两侧空格。例如 Hunter=RBOMB;OTHER 使用 RBOMB。
- 超级武器类型仍需配置 Type=HunterSeeker，支持当前 NPSE 类型 24 与原类型 13 的释放路径。
- 猎手是否自主寻敌由单位的 HunterSeeker=yes/no 决定；需要玩家直接选择时，还应设置 Selectable=yes。
- 只改变猎手类型，不额外增加数量或改变超武冷却。

### 自定义等效建造条件

在 GenericPrerequisites 中定义建筑组，单位用组名作为建造前提：

```ini
[GenericPrerequisites]
XXX=A1,A2,A3
YYY=B1,B2

[SomeUnit]
Prerequisite=XXX

[AnotherUnit]
Prerequisite=XXX,YYY
```

XXX 组内任意一座建筑即可满足该组；XXX,YYY 要求两组各至少拥有一座成员建筑。组内为“或”，多组之间为“且”。

也支持在 General 中采用原生风格定义：

```ini
[General]
PrerequisiteXXX=A1,A2,A3

[SomeUnit]
Prerequisite=XXX
```

成员必须是有效建筑类型 ID，逗号两侧不要加空格。组名不区分大小写；两种定义同名时 GenericPrerequisites 优先。避免与原生六组 Power、Factory、Barracks、Radar、Tech、Proc 重名。

只扩展普通正向 Prerequisite，不改变 PrerequisiteOverride、负向前提或其他扩展的多列表语义。修改规则后重新开局。

这里在GenericPrerequisites中定义新的Prerequisite而不在原本的General中定义的原因，是因为代码层面修改难度极大，容易破坏原有功能。相反重新开发一个新的区间段实现相同的类似功能是容易的。

### 分离反隐和反潜

保留原有 Sensors 和 SensorsSight，用两个可选开关分别关闭反潜或反隐。Sensors=yes 开启探测器；不写新增开关时默认同时反潜、反隐，两者共用 SensorsSight 探测距离。

```ini
[BOTH]
Sensors=yes
SensorsSight=6

[ANTI_CLOAK]
Sensors=yes
SensorsSight=6
SensorsAntiSub=no

[ANTI_SUB]
Sensors=yes
SensorsSight=8
SensorsAnticloak=no
```

- Sensors：探测器总开关；设为 no 时两个通道均不启用。
- SensorsSight：共享探测半径，单位为格；反隐沿用原生距离行为，反潜有效半径为 1 至 255。
- SensorsAntiSub：是否反潜，默认 yes；设为 no 关闭对 Underwater=yes 目标的探测。
- SensorsAnticloak：是否反隐，默认 yes；设为 no 关闭对非水下隐形目标的探测。
- 两个可选开关都为 no 时不提供这两种探测能力；不需要额外的 Sonar 或 SonarSight。

反潜按目标类型 Underwater=yes 区分，不按颜色或当前高度区分。死亡、离图及运输中的单位不提供反潜。反潜覆盖由同阵营有效探测单位共享，严格圆周边界不计入；邻近强制显形只使用邻近探测单位自己的开关与距离。

正常浮出、开火显形、所属关系及原生可见性例外继续生效，攻击水下目标仍需配置相应武器能力。修改规则后重新开局，联机各方使用一致功能版本及规则。

### 运输单位自动装载步兵

运输单位生产完成时，按 AutoLoadInf 列表自动装入步兵：

```ini
[MYTANK]
AutoLoad=yes
AutoLoadInf=E1,E1,SHK
```

AutoLoad 接受 yes、true、on 和 1，不区分大小写，其他值为关闭。AutoLoadInf 是按装入顺序排列的步兵类型 ID 列表；上例尝试装入两名 E1 和一名 SHK。

步兵 ID 必须存在于 InfantryTypes。空项、未知类型或超过功能容量的项目不会成为有效乘员。应验证实际生产、部署、损坏和多人场景中的装载结果。

这不是附加 INI 文件加载功能，AutoLoad 不能填写文件名。适用已支持的 NPSE 357/359 版本。

### 固定对局随机种子

在游戏目录的 spawn.ini 中配置，用于复现测试和定位联机问题：

```ini
[Settings]
DeterministicRNG=Yes
DeterministicRNGSeed=123456
```

兼容 Seed 作为后备键：

```ini
[Settings]
DeterministicRNG=Yes
Seed=123456
```

种子缺失或无法解析时采用正常随机初始化。删除这些键或设置 DeterministicRNG=No 可恢复普通随机对局。固定种子只控制随机初始化，不能保证所有非随机因素均一致。

### 步兵部署切换类型

通过 MobileDeploy.TransformTo 指定部署后的步兵类型：

```ini
[E1]
Deployer=yes
MobileDeploy.TransformTo=SHK

[SHK]
Deployer=yes
MobileDeploy.TransformTo=E1
```

目标必须存在于 InfantryTypes，并使用当前规则实际采用的类型 ID。双向配置可来回切换，多个类型也可组成更长的切换链。

切换保留单位身份、所属阵营与经验，生命值按新旧最大生命值比例换算，武器、FLH、行走和开火序列采用目标类型。不会自动增加可生产类型或额外生成单位。不写字段时保留原版部署行为。

### 步兵护盾（实验功能）

为步兵增加一次性护盾，生命值降至阈值时触发，吸收指定伤害；耗尽后不恢复，治疗也不补充护盾。

```ini
[E1]
InfantryShield=yes
InfantryShieldPercent=40
InfantryShieldCapacity=100
InfantryShieldAnimation=MYSHIELD
```

InfantryShield 支持 yes、1、true、on 表示启用，no、0、false、off 表示关闭，不区分大小写。true 是正确拼写，ture 不作为有效值。InfantryShieldPercent 是触发时的生命百分比，默认 40；InfantryShieldCapacity 是护盾点数，默认 100。可用 InfantryShieldAnimation 指定动画，默认 WAWSHLD，如WAWSHLD的相关素材也没有，则默认不显示。

InfantryShieldAnimation 填写已注册的动画 ID，不带 .shp 后缀。上例需要在 rulesmd.ini 的动画列表注册（编号换成当前列表中未占用的编号）：

```ini
[Animations]
987654=MYSHIELD
```

在 artmd.ini 中定义该动画：

```ini
[MYSHIELD]
Image=MYSHLD
Rate=4
Start=0
End=15
LoopStart=0
LoopEnd=15
LoopCount=-1
Translucency=50
UseNormalLight=yes
```

Image 填写 SHP 文件名去掉后缀后的名称，上例对应 MYSHLD.shp；动画 ID 与 SHP 文件名可以不同。将 SHP 放入游戏实际加载的资源位置，帧号及调色板设置须与素材匹配；上例按 16 帧素材编写。未指定动画字段时使用 WAWSHLD，仍需确保该动画已注册且资源存在。

当前属于原型功能，应准备所需动画资源并单独验证存档、联机、投射物及视觉效果，不建议作为正式联机规则的默认依赖。

## 三、规则使用注意

- 将字段写入游戏实际加载的规则或地图覆盖中，不要依赖分析用的临时导出文件。
- 示例中的单位、建筑和阵营 ID 应替换为当前规则已注册的实际 ID。
- 修改规则后重新开局；不要假定旧存档自动取得新增字段或行为。
- 联机各方保持一致的功能版本和规则，并在目标游戏版本中验证。
