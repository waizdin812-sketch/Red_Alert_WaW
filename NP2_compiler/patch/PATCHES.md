# NP2Compiler 游戏功能与规则说明

在 NP2Compiler 中选择功能并导出游戏镜像。启动器直接使用安装目录中已有的 gamemd.exe，不再检查、安装或撤销这些补丁。

本文面向地图与规则作者，仅介绍功能效果、INI 配置方式及使用限制。
所有示例应写入游戏实际加载的规则文件或地图覆盖规则中；随机种子配置单独写入游戏目录的 spawn.ini。修改规则后建议重新开局，联机各方应使用一致的功能版本与规则。

## 一、修复与行为调整

大部分修复在启用补丁后直接生效。动画生成步兵所属、动画伤害和辐射伤害归属需要在动画段或武器段单独开启。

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

启用 `animation_infantry_owner` 补丁后，在 `artmd.ini` 的动画段写入下列字段。请将示例段名换为实际动画 ID。

```ini
[YOURANIMATION]
MakeInfantry=1
InfantryFromWarhead=yes
```

省略字段或填写 `no` 时沿用原版流程，未指定所属的动画仍由游戏选择生成步兵的阵营（通常为平民）。设为 `yes` 时，武器弹头直接播放带 MakeInfantry 的动画，才会将有效弹头来源单位的所属赋给该动画。

典型用法是弹头通过 AnimList 播放动画，动画用 MakeInfantry 索引规则中的 AnimToInfantry 列表。囚徒卡车释放平民属于这一路径，与 InfDeath=9 的基因突变不同。

已有明确动画所属不会被覆盖。没有有效开火单位或所属时保留原有回退行为；已生成的中立步兵不会追溯改属。地图独立动画、子动画、拖尾和其他扩展独立生成的步兵不保证适用。

生成兵种、数量和落点继续采用原规则。继承玩家所属的步兵按正常阵营关系参与 AI 判敌。

### 动画与辐射伤害归属修复

启用 `animation_damage_record` 补丁后，在 art.ini 动画段或规则文件的武器段设置。它与生成步兵的开关相互独立，可只启用其中一项。

```ini
[CROSSEXP1]
AnimeFromWarhead=yes

[RadEruptionWeapon]
RadFromWeapon=yes
```

省略字段或填写 `no` 时，动画、弹跳及辐射的延迟伤害使用游戏原有来源参数，原本无所属的伤害仍无所属。动画伤害与碎片伤害读取动画段的 AnimeFromWarhead，辐射读取辐射武器段的 RadFromWeapon。启用后，开火时记录来源，延迟命中时仍存活的来源单位可按原规则得到击杀经验。来源单位已死亡时只保留原阵营，其他单位不会代领经验。

修改后请重新开局。新版忽略旧版补丁保存在弹体、动画和辐射中的伤害归属标记。已经生成的步兵和游戏已明确指定的阵营保持原有归属。

旧兼容补丁 `animation_repair` 单独用于复现旧行为，与以上两项补丁均互斥。需在编译器中勾选对应补丁，单写 INI 字段不会安装补丁。

### 电脑玩家行为修复

在 NP2Compiler 的「修复 BUG」栏勾选「电脑玩家行为修复」，导出后重新开局。无需新增 INI 字段。仅对遭遇战中电脑控制的地面战斗车辆和步兵生效，包括有攻击武器的运输车和支援车。空中单位可以成为拦截目标，本补丁不接管飞机飞行。保留残血撤退和大队伍集结，不改变生产、武器伤害或阵营建造条件。

- 进攻途中扫描附近 24 格内的前方路线，考虑步兵、车辆、建筑和空中目标。可攻击的空地目标按距离比较，跳过友军和被动中立方。对有地面目标的载具，实际装载的乘员可能改变武器，能否防空取决于当前所用武器。
- 遇到地面目标时，统计附近同一小队可参战成员的生命值与火力，根据弹头对目标护甲的修正、伤害、连发和射击间隔估算交战结果，并考虑附近护卫的反击。这是局部估算，无法预测增援、弹道命中率和所有特殊武器效果。
- 对付不了的地面敌军或无法还击的空中威胁，尝试选择两侧可通行的绕行点，检查去程和回程是否穿过威胁范围。绕行每 60 帧检查位移，横纵位移绝对值之和不足半格就尝试更换绕行点。找不到路线、绕行达到 420 帧或威胁消失时恢复原任务。实际移动仍由游戏寻路控制。
- 绕行时每 8 帧检查一次可立即攻击的威胁。能够防空时可以停车拦截，遇到其他射程较短的地面威胁也可以还击。初次切换目标后优先保持约 48 帧，目标失效或追击距离过远时允许提前重选。持续开火时不会仅因其他目标稍近就频繁切换。
- 比较同一目标的连续距离，按相对接近速度最多预判 12 帧，提前后撤距离上限为 2.5 格。工程师和主武器带 Suicide=yes 的单位保留引擎原任务，不参与本补丁的选敌、拉扯、撤退、集结或防堵车。
- 有射程优势时利用射程外沿开火，敌人贴近时寻找能继续射击的位置再后撤。计算对空距离时包含 AirRangeBonus，停车由引擎实际射程判定。双方射程相当或处于劣势时，不因距离过近反复后退，武器最小射程除外。

另勾选「AI 堵车恢复」时，补丁还会记录移动／攻击指令、目标、目的地与实际位移。当单位在约 900 帧内持续收到变化的移动或攻击指令，却几乎未离开原处或原地绕圈时，会短暂向附近可通行格分散，约 120 帧后恢复原目标、任务和目的地。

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

在编译器中勾选“心灵探测线绘制保护”后导出。适用于通过签名校验的 NPSE 2.0 #359 游戏镜像，无需新增游戏规则字段。

历史记录的直接故障是 `DSurface` 绘制虚线时，从 ABuffer 读取了不可访问的 16 位像素。函数先按屏幕坐标取得环形缓冲区像素地址，再按线条斜率逐步推进，`EAX` 在循环中持续变化。日志能定位出错的读取与绘制路径，无法确定早期版本中是缓冲区生命周期还是坐标与绕回运算将地址带出了有效范围。

斜线循环中，纵向步长为负时，原代码在横向前进一个像素后只检查下界。从环形缓冲区的最后一个 WORD 向右一步，地址会等于不可读的上界。虚线图案还可能让后续几步继续前进后才读取像素，这与历史地址多落在页边界及其后 2–6 字节的现象相符。指令模拟已重现这个缺口，历史记录没有保存 ABuffer 上界，因此该解释仍需实局观测确认。

补丁补齐负纵向步长分支的上界绕回，使有效虚线继续绘制。它也检查初始像素和 ABuffer 内存范围。斜线循环若仍遇到异常地址，则结束该条线并按原路径解锁绘制面。升级时从原始基准重新导出。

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

只扩展普通正向 Prerequisite，不改变 PrerequisiteOverride、负向前提或其他扩展的多列表语义。AI 的基地规划会识别此类前提；它只用来判定前提建筑是否齐备，不能绕过原有的 RequiredHouses、ForbiddenHouses、Owner、TechLevel、工厂、阵营或建造上限检查。AI 最终下达生产前仍由原生 CanBuild 路径裁定，因此不符合阵营限制的建筑不会因本功能被生产。修改规则后重新开局。

这里在GenericPrerequisites中定义新的Prerequisite而不在原本的General中定义的原因，是因为代码层面修改难度极大，容易破坏原有功能。相反重新开发一个新的区间段实现相同的类似功能是容易的。

### AI 长列表读取修复

将 AI 基地规划读取的 `AlliedBaseDefenses=`、`SovietBaseDefenses=`、`ThirdBaseDefenses=`、`Powers=` / `PowersUnits=` 以及通过 `PrerequisiteXXX=` 定义的长列表缓冲区扩展到 1096 字节。未启用补丁时，原版约 128 字符后的内容可能被截断。该修复只扩大读取空间，不改写列表顺序和原有 AI 规则。

### 建筑插件多目标

启用 `powers_up_multiple` 后，一个插件建筑可列出多个允许附着的目标建筑：

```ini
[MYUPGRADE]
PowersUpBuilding=ABC,XXX,YYY
```

插件仍只能安装在其中一栋实际目标建筑上；逗号分隔的 ID 不要加空格。原有单目标写法保持不变。该功能只改变目标 ID 比较，不改变插件赋予的武器、电力、超级武器或升级槽数量规则。

### 建筑替换单位图标

建筑存在且属于本地玩家时，可按单位 ID 替换侧边栏图标：

```ini
[ABC]
CameoChangeTo.TANY=BRISICON
AltCameoChangeTo.TANY=BRISUICO
```

`CameoChangeTo.` 对应无星图标，`AltCameoChangeTo.` 对应一星图标。值是实际可加载的 cameo 资源名；不写字段、建筑失去所属、被摧毁或出售时继续使用单位原图标。多座建筑同时给出同一规则时按当前建筑列表中最先找到的有效建筑取值。

### 仅展示单位图标

在单位或载具类型段设置 `OnlyShowCameo=yes`，可保留侧边栏图标和悬停名称，但点击图标不会开始生产：

```ini
[DISPLAYUNIT]
OnlyShowCameo=yes
```

省略或设为 `no` 时不改变原版生产。此项只阻止侧边栏点击，不能替代 Owner、Prerequisite、TechLevel 或触发脚本的建造限制。

### 建筑转换现有单位与生产项

建筑类型段可同时控制场上已有单位和生产列表：

```ini
[ABC]
UnitChangeTo.TANY=SHK
UnitChangeTo.GRIZ=HTK
ProductionChangeTo.TANY=SHK
```

拥有 `ABC` 时，同一玩家现存的 TANY 立即转换为 SHK；步兵及地面车辆均支持，生命值按新旧最大生命值比例换算。`ProductionChangeTo.TANY=SHK` 则将对 SHK 的建造查询转为原 TANY 的原生可建造性判定：TANY 的前置、阵营限制、科技等级、工厂和建造上限有任一不满足，SHK 同样不可建造。只支持步兵转步兵、车辆转车辆。跳过运输中的乘员。建筑离场后停止替换生产项，已转换的场上单位不会自动变回。该功能只处理玩家所属单位，不处理机场飞机，也不强制影响 AI。

### 寄生定身取消选中与 CanDecloak

启用补丁后，Warhead 段可写入：

```ini
[PARA]
Paralyzes=32767

[NO_CLOAK_BREAK]
CanDecloak=no
```

`Paralyzes=32767` 首次定住玩家单位时清除当前选择状态，单位仍可手动重新选中。`CanDecloak` 缺省为 yes；设置为 no 时跳过该次受击触发的破隐动作。

### 免疫隐身升级

在建筑或单位段设置 `ImmuneToCloak=yes`。除了原有的隐身场免疫，还会跳过升级超武和工具箱的隐身授予。保留已拥有的隐身能力，也不拦截其他属性升级。

### 防御塔与平民赏金

```ini
[MY_TOWER]
GetsBounty=yes
VeteranGetsBounty=yes
EliteGetsBounty=yes

[CIVILIAN_TARGET]
CivilianBounty=yes
```

三个等级开关写在击杀方。建筑直接击杀时按建筑所属方结算，沿用原有赏金数额和效果。仅当被击杀者所属国家为 Civilian 时检查受害者段的 `CivilianBounty`，默认 no。己方、友军及无赏金资格的攻击者仍不获赏金。没有击杀者对象的伤害无法识别防御塔。

### 战机扫射中途换目标

启用后不需要额外标签。战机或子机进入五连发的后四个射击阶段后换目标，会重新进行攻击位置与射程判断。仍攻击相同目标时保持连发。判断依据为实际扫射状态，适用于进入该状态的所有飞机。

### EMP 停止载员射击

```ini
[MY_EMP_WH]
EMEffect=yes
PassengersEMP=yes
```

`PassengersEMP` 默认 no。载具实际接受 EMP 后，开放式载员的射击检查使用当前载具的 EMP 剩余时间。到期或离开该载具即解除这项限制。较短且被原版拒绝的 EMP 不覆盖已有状态，接受新一轮 EMP 时按新弹头设置处理。

### 时空军团兵进入步兵坦克修复

修复 TemporalClass 在可载员射击单位的复合变形逻辑中为空时的崩溃。时空军团兵进入英国皇家步兵坦克后开火会触发该空指针路径；普通载员射击单位的时空军团兵攻击逻辑保持原样。本补丁仅适用于 NPSE 2.0 #359。

### 国家防御建筑老练等级

在国家段增加以逗号分隔的 `VeteranDefenses=` 建筑 ID 列表，列表中的建筑会以老练等级出现：

```ini
[CountryName]
VeteranDefenses=GAAAGUN,NASAM
```

省略或设为空时保持原版。只有列表中精确匹配的建筑类型会生效。本补丁仅适用于 NPSE 2.0 #359。

### 坦克碉堡收起时弹出乘员

坦克碉堡段设置 `Bunker=yes` 且配置了 `UndeploysInto=` 时，玩家开始收起建筑后，补丁会先调用游戏原生碉堡卸载逻辑，把内部坦克移到可用的相邻格，再继续原有收起流程。未装载单位的建筑不受影响。此 Hook 与 Ares 的 PrismForward 卖出 Hook 共用 `0x447113`，同时加载 Ares.dll 时可能被 Ares 覆盖。

### 自定义升级语音

单位或建筑类型段可以写入 `PromotedSound=`，值为 EVA 副官语音 ID，例如：

```ini
[TANY]
PromotedSound=EVA_UnitPromoted
```

字段未设置或语音 ID 无效时，继续播放原版升级语音。此功能由 NP2Compiler 写入 gamemd.exe，不使用 Ares DLL。

### 断电后继续使用雷达

`Radar=yes` 的建筑可在自身规则段增加 `NoPowerRadar=yes`，使其在普通电力不足时继续提供雷达：

```ini
[YOUR_RADAR_BUILDING]
Radar=yes
NoPowerRadar=yes
```

省略或设为 `no` 时沿用原版断电行为。该选项只影响普通电力不足导致的雷达关闭，建筑原有的 EMP、干扰器和其他资格检查仍生效。修改后重新开局。

### 防空武器地下目标修复

防空弹体不会再对处于地下层的钻地单位开火，避免炮弹落在单位地面坐标附近后误伤上方的地面单位。该检查按弹体的 `AA=yes` 属性及目标实际所在层判断，不改变非防空弹体的攻击规则。本补丁仅适用于 NPSE 2.0 #359。若游戏同时加载 Ares.dll，本补丁与 Ares 在同一原生位置安装的时空军团兵载员射击修复可能冲突，因此不要同时启用。

### 静止单位移动音控制

启用补丁后，可在单位规则段设置 `MoveSoundWhenIdle=no`，让静止单位不再持续播放 `MoveSound`。单位真正移动时仍播放移动音；省略字段或设为 `yes` 时保持原版行为。该选项优先于 `IdleRate` 带来的静止动画播放：

```ini
[YOURUNIT]
IdleRate=8
MoveSound=...
MoveSoundWhenIdle=no
```

此 Hook 与 Ares 的 `FootClass_Update_MoveSound` 使用同一地址。NP2Compiler 的独立运行测试目录没有加载 Ares.dll，因此可以生效；同时加载 Ares.dll 的部署环境可能由 Ares Hook 覆盖此设置。

### 载员与坦克碉堡的射程加成

启用 `container_weapon_bonus` 后，可以逐类覆盖载员和坦克碉堡的全局射程加成，也可以让单个乘员或坦克免除相应射程加成：

```ini
[FORTRESS]
OpenTopped=yes
OpenToppedRangeBonus=4
OpenToppedDamageMultiplier=1.5

[TANY]
OpenToppedBonus=no

[BUNKER]
Bunker=yes
BunkerDamageMultiplier=2.0
BunkerROFMultiplier=1.5
BunkerWeaponRangeBonus=3

[GRIZ]
BunkerBonus=no
```

缺少容器侧数值时读取 Rules 全局值。`OpenToppedBonus=no` 和 `BunkerBonus=no` 会关闭对应容器的射程、伤害和坦克碉堡射速加成。单位级倍率在其原有全局倍率读取点替换该数值，不改写 Rules 全局值。

### AI 堵车恢复

启用 `ai_traffic_jam` 后自动包含 `ai_trigger_modify`。仅电脑控制的地面步兵和车辆会被监测：连续约 900 帧几乎未移动、反复收到移动或攻击命令后，单位会确定性地向附近可通行格短暂分散，约 120 帧后恢复此前目标、任务和目的地。玩家单位、空军及普通静止单位不会触发；无需 INI 字段。

### 分离反隐和反潜

保留原有 Sensors 和 SensorsSight，用两个可选开关分别关闭反潜或反隐。Sensors=yes 开启探测器；不写新增开关时默认同时反潜、反隐，两者共用 SensorsSight 探测距离。

```ini
[BOTH]
Sensors=yes
SensorsSight=6

[ANTI_CLOAK]
Sensors=yes
SensorsSight=6
SensorsAntiCloak=yes
SensorsAntiSub=no

[ANTI_SUB]
Sensors=yes
SensorsSight=8
SensorsAntiCloak=no
```

- Sensors：探测器总开关；设为 no 时两个通道均不启用。
- SensorsSight 以格为单位，两个通道共用 1 至 255 格的探测半径。
- SensorsAntiSub：是否反潜，默认 yes；设为 no 关闭对 Underwater=yes 目标的探测。
- SensorsAntiCloak 默认 yes。设为 no 关闭对非水下隐形目标的探测。
- 两个可选开关都为 no 时不提供这两种探测能力；不需要额外的 Sonar 或 SonarSight。

兼容旧拼写 `SensorsAnticloak`，建议使用 `SensorsAntiCloak`。Underwater=yes 目标优先使用反潜。其他目标进入隐身状态后使用反隐，判断依据是当前状态，涵盖不同来源触发的同一隐身状态。死亡、离图及运输中的单位不提供探测。距离恰好等于半径时不计入。邻近强制显形只使用邻近探测单位自己的开关与距离。新版尚待实机验收。

正常浮出、开火显形、所属关系及原生可见性例外继续生效，攻击水下目标仍需配置相应武器能力。修改规则后重新开局，联机各方使用一致功能版本及规则。

### 运输单位自动装载乘员

运输单位生产完成时，按 AutoLoadInf 和 AutoLoadUnit 列表依次装入步兵与车辆：

```ini
[MYTANK]
AutoLoad=yes
AutoLoadInf=E1,E1,SHK
AutoLoadUnit=2TNK,2TNK
```

AutoLoad 接受 yes、true、on 和 1，不区分大小写，其他值为关闭。AutoLoadInf 和 AutoLoadUnit 分别是按装入顺序排列的步兵与车辆类型 ID 列表；上例尝试装入两名 E1、一名 SHK 和两辆 2TNK。AutoLoadInf 列表先处理，之后处理 AutoLoadUnit。

步兵 ID 必须存在于 InfantryTypes，车辆 ID 必须存在于 VehicleTypes。乘员数受载具的 Passengers 限制。对于 Gunner=yes 的多功能步兵车，装载会同步切换乘员对应的炮塔。更新编译器后，旧引擎需重新导出才能获得此修复。

玩家和 AI 工厂各自的生产完成流程都支持自动装载。该功能不会补装开局赠送、地图预置或已经出厂的车辆。自动装载按载具所属方创建指定乘员，不要求该国家能在兵营中单独训练该步兵。

例如在已有的 [FV] 段内加入以下两行，重新开局并生产一辆新的多功能步兵车。

```ini
AutoLoad=yes
AutoLoadInf=E1
```

从 VSCode 或命令行运行 WAWlauncher.py 时，单人启动会读取根目录 rulesmd.ini 的完整快照。该开发模式适用于当前未加密、无校验的 expandmd99.mix。启动器保留原文件，临时使用含本地规则的副本，游戏退出后自动还原。调试器强制停止时，下次通过新版启动器启动游戏前会先检查并恢复原包。游戏运行期间请勿修改或分发这个临时包。要恢复默认规则，可在开局前移走散装 rulesmd.ini。联机和打包版启动器不启用此覆盖。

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

通过 InfantryDeployTo 指定部署后的步兵类型：

```ini
[E1]
Deployer=yes
InfantryDeployTo=SHK

[SHK]
Deployer=yes
InfantryDeployTo=E1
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

### 扩展直升机落点预留修复（chmcv_landing）

在「修复 BUG」中选择，默认关闭，无 INI 开关。已选中的 CHMCV 下降时，本地光标会查询能否部署。若 Jumpjet 已有落点预留，原引擎在查询前撤销预留，返回时可能没有恢复。两端随后执行同一条停止或部署命令，只有一端会把自己所在的格子当成已被占用。

该项在合法性检查结束后，使用引擎原有占位函数恢复同一架 CHMCV、同一运动组件此前已有的预留。保留原来的合法性结果、朝向、选敌、随机数和联机校验。测试版只在原 5903 的 47 项基础上增加这一项，关闭上述朝向干预。所有联机端须统一引擎文件。详见 [原理和复建方法](../5903/CHMCV_LANDING.md)。
