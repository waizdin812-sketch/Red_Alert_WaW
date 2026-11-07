# gamemd.exe 步兵逻辑逆向分析（静态证据版）

> **2026-10-29 更新与纠错优先级**：本文件保留历史推断，不能把全文当作统一结论。最新样本证据见 [阶段总报告](gamemd_infantry_findings_20261029.md) 及五个后续专题：盖特 [gatling](gamemd_infantry_gatling_followup_20261029.md)、部署移动 [movement](gamemd_infantry_movement_followup_20261029.md)、装弹 [reload](gamemd_infantry_reload_followup_20261029.md)、护盾 [shield](gamemd_infantry_shield_followup_20261029.md)、飞行传感器 [flight sensors](gamemd_flight_sensors_followup_20261029.md)。当前已确认扣弹和空弹门、盖特阶段选择器和类型加载、部署移动的动画状态丢失风险、铁幕式时间无敌、JumpJet选定路径的传感器迁移缺口；正常步进装弹调度、独立可消耗护盾、完整飞行补偿、多武器输入/捡枪仍未完成。EXE 未改写，尚无完整游戏、存档、联机验证。

## 目标与样本

> **范围修正（按用户要求）**：最终实现只能写入 `gamemd.exe` 本身，不能依赖 Ares、Phobos 或任何外部 DLL。Ares/Phobos 代码在本文中仅作为类布局、旧版地址命名和可能的语义对照，不能证明当前 `gamemd.exe` 已具备对应功能。凡是没有在当前 exe 的反汇编/数据/运行时中确认的能力，一律标为未知或需要新增机器码。

- 样本：`gamemd.exe`，SHA-256 `0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`。
- PE 映像基址：`0x400000`；入口点：`0x7cd80f`；`.text` RVA `0x1000`，大小 `4060045`。
- REA 现有清单证据：`zizouqi/evidence/engine/rea-inspect.json`，Evidence `ev_12dcf2b09cea3f6df70b1b3c12eb086057c5a4be2c3ba62a3ca5bda822b0a936`。
- 可复现的窗口提取器：`tools/infantry_static_evidence.py`；本次生成 `zizouqi/evidence/engine/infantry-static-evidence.json`，绑定反汇编文件 SHA-256 `aad0ff0fefdef251c9e17e52332e3a403f4eada59b9c8fb40f4587699cd9b214`，记录 9 个步兵/火控种子地址及其上下文窗口。
- 同一证据文件还记录当前 `gamemd.exe` 中 ASCII 规则键的文件偏移：`Ammo`、`Reload`、`EmptyReload`、`ManualReload`、`Sensors`、`SensorsSight`、`DeployFire`、`DeployFireWeapon`、`Shield/ForceShield`、`Deployer`、`JumpJet` 等均能找到字符串。字符串只能证明数据/规则名称被打包进 exe，不能单独证明对应逻辑已被步兵调用；下一步必须追踪这些偏移的交叉引用。
- 现状限制：REA 记录的 Ghidra/IDA provider 均未配置，清单分析没有反编译、交叉引用或运行时观测；`gamemd.json` 中的函数地址是候选地址，状态为 `candidate-unverified`。因此本文将“样本直接观察”和“引擎源码/规则推导”严格分开。

## 已定位的原生函数候选

| 功能 | 候选地址 | 证据与可信度 |
|---|---:|---|
| `Infantry_ctor` | `0x517A50` | `gamemd.json` 候选；反汇编片段初始化 `this+0x6c0..0x6e8`，但尚未由 IDA/Ghidra 验证 |
| `InfantryType_ctor` | `0x5236A0` | 候选；与 Ares `InfantryTypeClass` 布局可交叉核对 |
| `Infantry_FiringAI_action_selection` | `0x520888` | 候选 |
| `Infantry_FiringAI_fireframe_selection` | `0x52094C` | 候选 |
| `Infantry_FiringAI_frame_gate` | `0x5209A0` | 候选 |
| `Infantry_ReadSequence` | `0x523D00` | 候选 |
| `Unit_UpdateFiring` | `0x736DF0` | 候选；步兵射击最终共享 Techno/Unit 火控 |
| `Unit_UpdateRotation` | `0x736990` | 候选 |
| `Weapon_ctor` / `Weapon_CalculateSpeed` | `0x771C70` / `0x7729F0` | 候选 |

### 反汇编交叉引用补充

仓库内的 `Ares/small_Ares/gamemd.disasm.txt` 是与当前样本对应的完整反汇编文本。对候选地址做了直接字节级核对，得到以下更强的静态事实：

- `0x517A50` 确实以典型 `this` 指针进入，并初始化步兵对象尾部区域：`this+0x6C0` 写入类型指针，`+0x6C4` 写入 `-1`，`+0x6C8/+0x6D0/+0x6D4` 清零，`+0x6D8..+0x6DD` 连续清零，`+0x6E8` 写入 `2`。这证明候选是对象构造路径，而不是普通调用点；字段语义仍需类布局或调试符号确认。
- `0x520888` 根据 `this+0x6DB` 和类型数据中的 `+0xE3C` 分支，调用虚表偏移 `0x558` 并传入动作码 `0x29`、`0x28`、`0x08` 或 `0x04`。这与步兵部署/射击/动画动作选择的候选解释一致，但动作码名称不能仅凭静态字节确定。
- `0x52094C` 读取 `this+0x6C0`，随后 `0x5209A0` 读取 `this+0x68D` 并写回 `1`；这构成“火控选择 -> 帧门控/状态写回”的连续调用链证据，支持盖特林状态机应接在火控动作选择之后。
- `0x523D00` 分配 `0x120` 字节栈帧并循环解析 0x20 长度的文本/序列数据，随后比较序列键并写入临时结构；它确实是数据驱动的步兵序列读取入口。
- `0x736DF0` 先检查 `this+0x2B4`（当前武器/火控上下文候选），再经虚表调用获得动作结果，并通过 `0..0xB` 跳转表分派。步兵火控最终落入通用 Techno/Unit 火控状态机，而非独立的“步兵专用武器发射器”。
- `0x7415A9` 先读取 `this+0x2B4`、类型数据和类型字节，再在满足条件时调用虚表 `+0x480`；这与武器索引/目标条件切换的候选 Hook 位置吻合，但 `+0x2C0` 的精确字段名尚未确认。
- `0x51AB5C` 明确读取 `InfantryClass` 的 `+0x674`、`+0x6C0`，并调用虚表 `+0x500`、`+0x558` 等移动/动作接口。部署后移动若要实现，应在此类目的地与 locomotor 分支上改写，而非只修改 `DeployFire`。

这些是**反汇编观察**；它们没有被提升为“已运行验证”的结论。

## 能力矩阵

| 用户问题 | 静态结论 | 实现边界 |
|---|---|---|
| 盖特/加特林逻辑 | **可实现，原版步兵专属支持未证实**。Phobos 有 `UnitClass_ApproachTarget_SetWeaponIndex` (`0x7415A9`) 与武器索引/切换扩展；`WeaponTypeExt` 还提供 burst、ROF 等字段。 | 用多个武器、burst/ROF 或 Hook 实现阶段式射击；若要求真正“升档后持续旋转/转速状态”，需新增步兵扩展状态并接入 `Infantry_FiringAI_*`。|
| 部署后移动 | **原生 GI 部署语义倾向于原地部署，但不是结构性不可能**。`InfantryTypeClass` 有 `Deployer`、`IsDeployed()`；Phobos 明确存在 `InfantryClass_SetDestination_JJInfFix` (`0x51AB5C`) 和 `FootClass_ApproachTarget_DeployToFire` (`0x4D580B`)。 | Hook 部署状态下的 destination/locomotor 检查，允许移动；同步处理占地位、动画、射程和 undeploy 条件。不能仅改 `DeployFire=yes`。|
| 护盾特效 | **当前 exe 尚未证明有通用 Infantry shield 对象**。`ForceShield` 规则/动画只能证明超级武器效果存在，不能证明步兵可携带护盾。 | 只有在 exe 中找到步兵受伤路径、额外 HP/状态槽、护盾动画调用和存档字段后，才能做纯 exe 补丁；否则必须新增对象状态与机器码。|
| 装弹/弹药 | **通用 Techno/Foot 字段支持，步兵可利用但需核验**。规则注释定义 `Ammo`、`Reload`、`EmptyReload`、`ManualReload`；Phobos `ObjectInfo` 读取 `pFoot->Ammo`。 | `Ammo>0` 可做有限弹匣；需要确认原版步兵 Update 是否进入 reload 分支，必要时在 `TechnoClass_Fire`/步兵 AI 加 Hook。|
| 飞行兵反隐 | **当前 exe 是否允许 Infantry + JumpJet + Sensors 尚未确认**。规则中有飞行兵和传感器相关字段，但不能用 Phobos Hook 代替 exe 证据。 | 需要在 exe 的目标筛选、可见性、JumpJet 更新路径中确认现成分支；若无，则在 exe 内插入扫描与传感器更新代码。|
| 多武器切换 | **可实现**。步兵已有 `Primary/Secondary/ElitePrimary/EliteSecondary`、`IFVMode`、`DeployFireWeapon`；Phobos 有 weapon index 与 disallow moving 扩展。 | 通过目标类别、部署态、弹药、 veterancy 或玩家命令切换 weapon index；需处理网络同步与 HUD。|
| 捡取武器 | **原版步兵捡取地面武器未发现直接字段，结论为未知/需新增**。`WeaponTypeExt::SkipWeaponPicking` 是武器选择过滤，不是拾取系统。 | 可做掉落物对象 + `InfantryClass::WhatAction/ObjectClickedAction/UpdatePosition` Hook，拾取后改 Primary/Secondary 并序列化；需定义掉落、所有权、同步和死亡返还。|

## 外部扩展源码：仅作对照，不是 gamemd 证据

以下内容不能用于宣称原版 `gamemd.exe` 已实现功能，只能帮助定位纯 exe 逆向时应寻找的语义：

- Phobos 显示一种可能的部署武器选择形态：读取 `DeployFireWeapon`，再调用 `SelectWeapon(Target)`/`Fire`。纯 exe 分析必须在 `gamemd.exe` 中独立确认同样的读取和调用链，不能直接移植该结论。
- Phobos 的传感器 Hook 展示了“位置改变时刷新传感器”的一种实现；当前 exe 仍需检查是否有对应原生调用。
- Phobos 的 `ShieldClass` 说明完整护盾需要独立状态、伤害分流、动画和存档；这些都必须在 exe 内找到或新增，不能作为原版能力引用。
- Phobos 的弹药扩展字段说明有限弹匣需要“开火扣弹、空弹选择、计时器、补弹/存档”多个 exe 级路径；当前结论只能来自 gamemd 自身对 `Ammo`/`Reload` 等字段的读取交叉引用。
- 外部源码中的 `SkipWeaponPicking` 不是 gamemd 证据。纯 exe 方案必须先找到地面对象、碰撞/点击、武器指针替换和存档协议；目前这些在当前样本中仍未确认。

## 现有步兵逻辑骨架

1. `InfantryTypeClass` 保存序列动画、卧倒射击帧（`FireProne`/`SecondaryProne`）、占领武器、死亡动画及部署/跳跃属性。
2. `InfantryClass` 继承 `FootClass`，因此移动、目标、传感器、伤害、火控和 locomotor 大部分来自通用 Foot/Techno 管线；`SequenceAnim` 和 `IsDeployed()` 是步兵专属状态入口。
3. GI 的 `rulesmd.ini` 实例同时设置 `Deployer=yes`、`DeployFire=yes`、`ElitePrimary/Secondary`、`IFVMode=2`，说明“部署态武器”和“多武器”在数据层已存在。
4. Ares/Phobos Hook 地址表显示部署 AI、部署开火、传感器、JumpJet、武器选择和护盾都已有稳定的扩展插入点；这些是实现新功能的优先入口。

## 可扩展功能优先级

### 低风险（主要 INI/已有扩展）

- 部署态改用第二武器、精英换枪、burst/ROF 阶段射击。
- JumpJet infantry + Sensors，形成飞行反隐步兵。
- ShieldType 绑定、破盾/重生武器和动画。
- Ammo/Reload 有限弹匣（先用现有 Foot/Techno 字段验证）。

### 中风险（需要 Hook 和同步）

- 部署后可移动：放宽 deployed locomotion，保持部署动画并限制转身/速度。
- 盖特林状态机：`warmup -> spin -> burst -> cooldown`，按目标丢失、移动和受击重置。
- 玩家主动切换 Primary/Secondary，加入冷却、弹药和 AI 选择策略。

### 高风险（新增对象/存档协议）

- 捡取/丢弃武器：地面对象、拾取范围、阵营权限、死亡掉落、网络事件和 save/load。
- 可组合模块系统：护盾、隐身探测、武器槽、部署模式全部作为 InfantryExt 数据并纳入序列化。

## 规则实例交叉验证

当前 `rulesmd.ini` 已经包含可作为实验基线的真实单位：

| 单位 | 规则证据 | 可验证问题 |
|---|---|---|
| `E1` GI | `Deployer=yes`、`DeployFire=yes`、`Primary=M60`、`Secondary=Para`、`ElitePrimary=M60E`、`EliteSecondary=ParaE`、`IFVMode=2` | 原版部署态是否锁定移动；部署态使用哪一个武器；精英升级是否替换两把武器 |
| `GGI` Guardian GI | `Deployer=yes`、`DeployFire=yes`、霰弹枪/导弹双武器、`IFVMode=16` | 部署态双武器、对地/对空选择及弹药逻辑 |
| `ADOG` / `USDOG` / `DOG` | `Sensors=yes`、`SensorsSight=10` | 传感器对隐形目标的实际探测半径 |
| `SAS` | `Sensors=yes`、`SensorsSight=5`，同时拥有 `Primary=MP5`、`Secondary=Sapper` | 步兵传感器与多武器共存 |
| `GRD` | `Deployer=yes`、`DeployFire=yes`、`Primary=UKGrenade`、`Secondary=UKGrenadeAA` | 部署态对地/对空武器切换 |
| `SBS` | `Deployer=yes`、`DeployFire=yes`、`Primary=SBSWeapon`、`Secondary=SBSMortar` | 部署态主副武器和抛射武器组合 |

这些条目证明数据层已经覆盖“部署、多武器、精英武器、传感器”组合；它们仍不能证明当前 exe 对所有组合都没有硬编码限制，需在最小地图中逐项记录。

## 建议的最小实验矩阵

1. **E1 移动实验**：同一 GI 分别处于未部署、部署、受攻击、重新移动四种状态；记录位置、动作码、`IsDeployed`、武器索引和是否自动收起。
2. **GGI 武器实验**：对地面、空中、隐形目标各测试未部署/部署/精英三组，记录 `SelectWeapon` 结果和实际弹体。
3. **SAS/DOG 反隐实验**：目标在传感器半径边界内外移动，分别使用普通步兵和 JumpJet 步兵，记录探测、自动瞄准和移动后传感器刷新。
4. **Ammo 实验**：给测试单位设置有限 `Ammo`，记录每次开火、`ReloadTimer`、空弹武器和建筑补弹行为；必须区分“射击冷却”与“装弹计时”。
5. **Shield 实验**：绑定一个 `ShieldType`，记录承伤、破盾动画、穿透伤害、重生和存档/读档后的 HP。
6. **拾取原型实验**：先不改 gamemd；用 Phobos 新对象模拟掉落物，只验证对象所有权、碰撞半径、网络事件和存档字段，再接入 Infantry 的点击/移动状态机。

## 下一步验证顺序

1. 配置可用的 Ghidra 或 IDA provider，对上述候选地址做函数边界、字符串引用和交叉引用验证。
2. 以 `Infantry_ctor`、`Infantry_FiringAI_*`、`Infantry_ReadSequence` 为种子，追踪 `Deployer/DeployFire/Ammo/Sensors` 的实际读取路径。
3. 运行最小地图实验：GI 部署移动、有限弹药、JumpJet 反隐、护盾受伤/破盾、多武器切换；记录帧级证据。
4. 只在二进制路径与运行时实验均确认后，提交 gamemd 补丁或 Phobos/Ares 实现。

## 证据纪律

- **观察**：样本哈希、PE 区段、REA 清单、候选地址和 Ares/Phobos 源码中的 Hook 名称。
- **推导**：由公开类布局、规则字段和 Hook 目标推断的实现路线。
- **未知**：候选地址尚未由反编译器确认；静态源码不能证明当前 gamemd 在运行时一定执行某分支；“能扩展”不等于“原版已支持”。

## 2026-10-22 补充的局部字节级观察

以下结论只来自当前样本对应的 `gamemd.disasm.txt` 文本窗口，并已用 `tools/verify_disasm_bytes.py` 对入口地址核验；没有把函数名或语义视为已由反编译器确认。

- `0x007415A9` 附近确实存在一个以 `this+0x2B4` 为候选目标/武器对象、以 `this+0x6C4` 类型对象字段为门控的火控路径。代码读取类型字段 `+0xD6A`、`+0xD29`、`+0xD28`，调用 `0x005F6360`、`0x005F6CD0`，并通过虚表 `+0x480` 触发对象动作。该窗口支持“目标条件和类型标志参与武器/动作决策”，但不能单独命名为盖特林、反隐或护盾。
- `0x007416A0` 起的后续路径读取 `this+0x8C`、类型对象 `+0xD28`，并在 `this+0x2B4` 与候选对象的类型位 (`[obj+0x14]`) 满足条件时选择 `this+0xE8` 或 `this+0xE4` 指向的对象。这里是多候选对象选择的强静态证据；具体对象类别仍未知。
- `0x0051AB4A`–`0x0051AB95` 在目标/坐标比较后检查 `this+0x674`，调用其虚表 `+0x10`，随后读取 `this+0x6C0` 类型对象的 `+0x67C` 并经虚表 `+0x48` 构造后续动作参数。该段可作为 destination/状态转换候选入口，但尚未证明“部署后可移动”。
- `0x00523D00` 是明显的序列/类型数据读取窗口：建立约 `0x120` 字节栈临时区，读取 `this+0xE3C`，调用 `0x00528A10` 并继续解析多个记录。它支持动画/序列数据读取存在，但不能从静态窗口直接推导动作码名称。

当前仍未完成 Ghidra/JDK provider 配置，故没有可靠的函数边界、反编译伪代码、间接调用解析或运行时证据。此前 Ghidra BITS 下载任务已失败，残缺 ZIP 不可用；等待完整官方 ZIP 时继续使用字节核验过的静态反汇编推进。

## 字段状态索引补充

`tools/scan_infantry_field_usage.py` 对反汇编文本建立了字段引用索引，结果保存于 `zizouqi/evidence/engine/gamemd-infantry-field-usage.json`。这是地址级文本证据，不是反编译器数据流。

- `this+0x6DB` 在构造路径 `0x517AA4/0x517E60` 被初始化；在 `0x51DAB6` 与 `0x51DAC8` 被明确写为 0/1；随后在 `0x52088A`、`0x5208D6`、`0x520952` 等火控路径读取。`0x51DAB6` 的 0/1 选择由前置状态码分支决定，说明它是跨多个动作周期使用的状态位，而非一次性局部变量。
- `this+0x68D` 在 `0x520912` 被置 1，在 `0x5209A0` 读取并在 `0x520A03/0x520AD2` 清零；另有 `0x51BDE7` 和 `0x521228` 读取。该模式支持“火控/动作门控 latch”推断，但字段具体名称仍未知。
- 类型对象偏移 `+0xD29`、`+0xD2D` 在 `0x7114xx/0x714dxx` 写入，在 `0x5F6CE6`、`0x7415xx` 读取；`+0xD6A` 在多个逻辑路径读取。它们是实际运行时类型标志候选，不能仅按规则字符串命名。
- `this+0xE3C/E40/E44` 在 `0x523D00` 附近序列/类型读取路径及 `0x52095A/0x520962` 火控分支中出现，说明类型数据对象确实参与动作/武器选择；尚未证明这些偏移对应某一具体规则字段。

这些证据仍不足以证明原版已经支持盖特林、护盾、装弹或捡枪；它们为后续 Ghidra 数据流追踪提供了优先入口。

## Ammo/Reload 静态证据补充

当前样本中，`Ammo` 不是只有字符串：

- `0x0041401A` 附近从类型对象读取 `+0x680`，若为 `-1` 则回退读取 `+0x684`，结果写入单位实例 `this+0x2FC`，同时初始化 `this+0x6C/0x70`。这构成“类型弹药配置 -> 实例当前弹药”的明确数据流。
- `0x00417868` 读取类型对象 `+0x684` 并在相关条件下触发 `0x006EC370` 与后续对象操作；`0x00419115`、`0x00419175`、`0x0041A6F5` 等多处将 `this+0x2FC` 与类型 `+0x684` 比较，形成弹药阈值/补充判断。
- `0x0041A6E0` 起路径在 `this+0x2FC` 未达到类型阈值时调用 `0x0065AE30`、`0x0065AD30`，随后向对象虚表传递参数；这比单纯字符串引用更强地支持原生存在弹药状态机。

这些地址还未证明该字段专属于 Infantry；它们位于通用对象路径，必须继续沿调用者和构造链确认步兵是否直接继承/使用。当前可以确认的是：原版引擎已有可执行的 Ammo 实例状态、阈值比较和补充路径，步兵是否能无额外补丁使用，仍需类型类与运行时验证。

## 当前功能证据矩阵（截至本轮）

| 功能 | 当前样本中较强的观察 | 状态 |
|---|---|---|
| Ammo/Reload | 实例 `+0x2FC` 与类型 `+0x680/+0x684` 的装载、阈值比较、补充调用 | 原生通用弹药状态已证实；Infantry 专属调用未证实 |
| 多武器/候选武器 | `0x7415A9` 附近根据类型标志、目标类型位在 `+0xE4/+0xE8` 等对象间选择，并经虚表 `+0x480` 动作 | 选择框架存在；Primary/Secondary 语义未证实 |
| 部署动作 | `+0x6DB` 状态位在 `0x51DAB6/0x51DAC8` 切换，火控路径读取；类型 `+0x6A8/+0x6AC` 装载线索 | 部署/动作门控候选；未证明部署后移动 |
| 盖特林 | 存在多状态动作码和 latch，但没有 spin/warmup/burst/cooldown 的已确认字段链 | 未证实 |
| 护盾 | 字符串和规则字段存在，但本轮未找到 Infantry 受伤路径中的 HP 分流/护盾对象调用 | 未证实 |
| Sensors/飞行反隐 | 规则键和类型装载字符串存在；尚未完成目标过滤函数的数据流 | 未证实 |
| 捡取武器 | `Pick` 无直接运行时字面引用证据；未找到地面对象到武器指针替换链 | 未证实 |

“未证实”表示证据不足，不表示功能绝对不存在；最终实现仍需 provider 级反编译、调用图和运行验证。

## 传感器/隐形过滤路径补充

`0x0043C3xx` 是一个具有明确目标筛选返回值的路径：它通过对象虚表 `+0x84` 取得类型对象，检查类型字节 `+0xCCE`，随后检查类型字节 `+0xD6A`；满足条件时返回 `0x0A`，否则继续检查自身/场景状态。该路径还读取场景对象 `+0x16AE/+0x16AF` 并检查候选对象类别码 `1`、`0xF`。

这比规则字符串存在更接近实际的传感器/隐形目标过滤逻辑，但当前没有完成函数边界和返回值调用者命名，因此只能标记为“目标可见性/类别筛选候选”。下一步应追踪谁调用该返回值、`+0xD6A` 的规则装载来源，以及 Infantry 的传感器类型是否流入该对象。

## `+0xD6A` 字段来源与步兵关联证据

为避免仅凭 Sensors 字符串命名字段，本轮以地址窗口检查 `+0xD6A` 的读写交叉点，并核验关键入口字节（均匹配当前样本）：`0x43C409`、`0x43D377`、`0x4C7608`、`0x51EDB4`、`0x522A72`、`0x53C49F`。

- `0x0051ED10`–`0x0051EE3B` 使用 `this+0x6C0` 类型对象，筛选对象可见/可攻击条件；读取类型 `+0xD6A` 后将本地类别/结果码设为 `0x1F`，再走后续目标筛选。这将字段连到 Infantry 火控候选路径中的目标选择，而非仅连到规则解析器。
- `0x00522A60` 读取 `this+0x6B8` 所指类型对象 `+0xD6A`；若该标志或 `+0xD94` 之一成立，且参数为 `0x117B`，才继续走特殊对象逻辑。这说明同一字段还参与 Infantry/Foot 邻近代码的条件路径，但参数含义未确认。
- `0x004C7608` 读取 `+0xD6A` 后通过虚表 `+0x480` 与 `+0x3C8` 触发一组对象更新；`0x004DA64D` 读取后调用通用对象方法并设置状态位。它们证明字段在其他运行代码中也有作用，具体语义仍需从写入端反编译确定。
- `0x00714Dxx` 是该字段字节写入候选区，但完整函数边界/字段名到偏移映射尚未由 Ghidra 确认。

因此目前可以把 `+0xD6A` 定为“类型级布尔/模式字段，影响 Infantry 目标筛选的候选”，还不能称为 Sensors、SensorsSight 或飞行反隐开关。下阶段需要把 `Sensors/SensorsSight` 的 INI 解析写入偏移与此处直接对上，并追踪检测半径/隐形标记测试。

## IsGattling / SensorsSight 已建立的字段链

- 规则装载窗口 `0x00714003` 将规则键 VA `0x843E58`（`Sensors`）读入类型字段 `+0xC9D`；`0x007142E8` 将 `0x843D50`（`SensorsSight`）读入数值字段 `+0x5F0`。
- `0x0071401D` 将 `0x843E4C`（`IsGattling`）读入类型字段 `+0xCD5`。这三个键到字段的映射来自同一类型装载器的实际参数和写入指令，强度高于字符串命中。
- `+0xCD5` 在 `0x43FE73/0x43FEDB`、`0x4496C7`、`0x44B119`、`0x737069`、`0x73B8F2`、`0x7431DA` 等路径被读取。`0x737069`/`0x73709B`/`0x7370B8` 在不同动作码与计时函数 `0x70DE70/0x70E000/0x70DDF0` 之间切换，随后递增 `this+0x148`；这形成了 Gattling 状态影响动作/计时的明确运行时链。
- `rulesmd.ini` 中实际存在 `IsGattling=yes`、`IsCyclicGattling=yes`、`TurretCount`、`WeaponCount` 的规则样例，但样例所在段落需要继续确认对象类别；规则存在不能单独证明 Infantry 支持所有组合。
- `SensorsSight` 已经是数值字段而非仅布尔开关；要证明飞行兵反隐，需要把 `this+0x5F0` 的读取与隐形目标检测范围比较连起来。

当前结论：原版 `gamemd.exe` 确有原生 Gattling 状态字段和状态机入口，也有原生 Sensors/SensorsSight 类型字段；是否能直接由 Infantry 使用，仍需确认 InfantryType 继承/装载范围及运行时对象类别。

## 2026-10-22 规则加载器范围复核

对 `0x00713F50–0x007145xx` 连续窗口进行了字节级复核。该窗口反复调用通用 INI 读取例程 `0x005295F0`（布尔/字节）与 `0x005276D0`（整数/字符串类值），并把结果写入同一类型对象的 `+0xCxx/+0xDxx` 字段。关键链如下：

- `0x00713FFC–0x00714010`：读取规则键 `Sensors`（字符串 VA `0x843E58`），写入类型字段 `+0xC9D`。
- `0x00714016–0x0071402A`：读取 `IsGattling`（`0x843E4C`），写入 `+0xCD5`。
- `0x00714030–0x00714078`：读取 `WeaponCount`/相邻计数配置，写入 `+0xCD8`、`+0xD0C`、`+0xD10`。
- `0x0071407E–0x00714111`：立即测试 `+0xCD5`，要求计数值 `+0xCD8 > 1`，随后按计数循环解析多组配置；这是 `IsGattling` 参与运行时类型初始化的直接证据。
- `0x007142E1–0x007142F5`：读取 `SensorsSight`（`0x843D50`），写入数值字段 `+0x5F0`。

这些指令均与当前 `gamemd.exe` 字节匹配（见 `doc/gamemd_infantry_loader_bytecheck.json`）。但窗口本身没有 RTTI/函数名信息，尚不能仅凭它证明该类型一定是 `InfantryTypeClass`；下一步必须确认调用该加载器时传入的对象构造器/类型表，以及 `InfantryType` 是否共享这组字段。因而当前可安全结论是：原版 EXE 存在可执行的 Gattling 与 Sensors/SensorsSight 类型字段链；“步兵可直接使用”仍属待验证项。

## InfantryType 构造器交叉证据

`0x005236A0` 候选构造器的字节窗口已核验（见 `doc/gamemd_infantry_ctor_bytecheck.json`）。入口调用 `0x00710AF0` 基类/共享初始化后，把对象虚表设为 `0x007EB610`，并初始化 `this+0xE3C/E40/E44/E48`、`+0xE50`、`+0xE6C`、`+0xEA4..+0xEC8` 等步兵类型对象区域。该对象随后显然还包含 `+0x5F0`、`+0xC9D`、`+0xCD5` 等更早布局字段，因为加载器窗口将这些偏移作为同一对象的成员读写。

这增强了“`Sensors/SensorsSight/IsGattling` 属于可被步兵类型对象承载的通用类型布局”这一判断，但仍不能独立证明加载器对所有 InfantryType 段落都执行；需要继续追踪 `0x00710AF0` 的调用者及对象注册表。

## Infantry 火控/部署状态窗口（新证据）

`0x005206B0–0x005209A0` 是步兵动作/火控候选路径的连续窗口，字节来自当前反汇编文本，尚未做函数边界命名。可确认：

- `this+0x2B4` 被当作当前目标/对象，先经虚表 `+0x2E4` 获取结果；随后根据 `this+0x68D` 状态位、对象类别和类型字段决定动作码。
- 类型对象 `this+0x6C0` 的 `+0xD94`、`+0xE3C` 指针对象的 `+0x5C8` 与 `+0x5A4` 被用于动作条件；结果通过虚表 `+0x558` 发出动作码 `0x04/0x08/0x1A/0x1D/0x28/0x29` 等。
- `this+0x6DB` 是跨多个动作周期读取的部署/状态门控位；它决定从类型对象 `+0xE40` 还是 `+0xE44` 取配置，并在特定条件下改用 `+0xE48`。这支持“部署态有独立动画/序列配置”的结论。
- 进入后续火控前，代码把 `this+0x68D` 置为 1，并在目标等于 `this+0x5A4` 时调用 `0x004DF0D0` 和虚表 `+0x500`。因此部署/动作状态会直接影响开火前的状态迁移。

该窗口没有发现允许部署态持续移动的直接分支；移动能力仍需沿 `0x0051AB5C` 的 destination/locomotor 调用者验证。它也没有护盾或拾枪对象调用，故这些功能不能从该路径宣称原生支持。

## destination 路径的部署约束

`0x0051AA48–0x0051AD17` 窗口显示目标/目的地处理并非简单“部署即锁死”：

- `this+0x674` 是目的地对象；为空时返回错误，否则调用其虚表 `+0x10` 检查有效性。
- 目标变化时先清理 `this+0x2A8`，再经虚表 `+0x500`、`+0x558` 更新动作/火控状态。
- 当 `this+0x6DB`（部署/状态门控位）为真、当前目标为空且类型对象 `+0xEBF` 与 `+0xEAC` 均为假时，代码向虚表 `+0x558` 发送动作码 `7`。这表明部署状态下目的地变化会触发显式动作迁移，而不是直接拒绝所有目的地。
- 路径还依据类型对象 `+0xD94`、对象类别和当前动作选择不同处理；没有看到“`6DB != 0` 就无条件禁止 destination”这一全局条件。

因此“部署后移动”在原版中仍未被证明已经开放，但静态证据表明可扩展入口应位于 destination/动作迁移分支，而不是简单删除 `DeployFire`。要实现稳定移动，需确认动作码 7 对应的 locomotor/undeploy 语义，并同步动画和网络状态。

## Ammo/Reload 与 Infantry 类型布局补充

规则加载窗口 `0x0071469F–0x007148EB` 明确写入一组弹药字段：

- `+0x680` 从键地址 `0x843AEC` 读取整数；
- `+0x684` 从键地址 `0x81BBE0` 读取整数；
- `+0x688`、`+0x68C`、`+0x6A4`、`+0x6A8` 等继续读取相关计时/阈值字段；
- 更早的 `0x00713343–0x00713357` 从 `ManualReload`（VA `0x844138`）读取布尔值写入 `+0xD24`。

这些指令与样本字节一致，说明 EXE 的类型加载器确实保存了手动装弹及有限弹药相关配置。结合运行时 `this+0x2FC` 与类型 `+0x680/+0x684` 的比较路径，可确认通用弹药状态机存在。当前仍不能把 `+0xD24` 或 `+0x680` 单独命名为 Infantry 专属字段；必须由 InfantryType 构造/调用者确认步兵是否直接走这条装弹路径。

## REA/rea-clean 环境诊断（2026-10-22）

使用 `npx.cmd -y rea-agents@6.7.0 doctor --client codex --json` 诊断：Node 24.19 与 Codex MCP 注册均正常，REA skill 版本对齐；但 Hopper、Ghidra、IDA、JADX、Kuna 均未配置可用分析引擎。此前 Ghidra BITS 下载任务已报瞬时超时并留下不完整文件；收到完整 ZIP 后需先校验，再解压并设置 `GHIDRA_INSTALL_DIR`，通过 REA provider 获取可靠函数边界/伪代码。未把低级模型生成的 `ziyouqi` 内容当作逆向证据。

## SensorsSight 运行时引用

字段交叉引用进一步确认 `+0x5F0` 不是死字段：

- `0x004DE7B0` 读取类型对象 `+0x5F0`，复制并平方（`imul`），随后与坐标/距离相关数据比较；这是传感器视距参与空间范围判断的强证据。
- `0x004DB362`、`0x004D7300` 读取 `+0x5F0`，非零时分别调用对象虚表 `+0x4EC`/`+0x4E8`，触发范围/探测相关更新。
- `0x0043C409` 所在目标筛选路径读取类型 `+0xD6A` 并返回 `0x0A` 等筛选结果；它与 `SensorsSight` 是不同字段，不能混称。

因此原版 EXE 确实有“类型级探测半径 -> 空间距离判断/更新”的原生链。步兵是否可直接开启飞行兵反隐，仍需确认 InfantryType 对象是否经过同一传感器更新调用，以及隐形目标的可见性标志是否在这些调用中被放宽。

## Shield/Ammo 字符串交叉引用扫描

新增 `tools/scan_string_xrefs.py`，使用 Capstone 对原始 `gamemd.exe` 全部可加载节扫描立即数操作数。对 `Shield`、`ForceShield`、`Ammo`、`Reload`、`EmptyReload`、`ManualReload` 的字符串 VA 未发现额外直接机器码立即数引用；已知规则加载窗口中的引用仍来自可解析的 `0x843xxx/0x844xxx` 地址。该结果不能证明护盾不存在，只说明字符串地址本身不足以定位受伤分流；护盾必须继续从 Techno/Foot 伤害入口和对象虚表调用追踪。

## 多武器选择路径

`0x007414E0–0x0074195E` 是明确的武器候选选择窗口：

- 读取当前目标 `this+0x2B4`，先检查目标类别、距离和类型字段 `+0xD28/+0xD29/+0xD2D/+0xD6A`。
- 通过虚表 `+0x2E4`、`+0x3F8` 取得目标/武器候选对象，并检查候选对象的 `+0xC0` 等标志。
- 在后续分支中按目标类别设置 `bl`，再从类型对象的 `+0xE8` 或 `+0xE4` 选择不同武器指针；候选武器经 `0x005F6CD0`、距离 `0x005F6560` 和目标可见/类别条件过滤。
- 选择成功后通过虚表 `+0x480` 执行武器/目标动作；失败则调用 `0x004D5690`。

这证明 EXE 有原生的“按目标类别在两个武器候选之间切换”的运行时逻辑。若 InfantryType 对象使用同一 `+0xE4/+0xE8` 布局，Primary/Secondary 或对地/对空切换可直接复用；但玩家主动切换、超过两把武器和捡枪仍需要额外状态与输入/对象生命周期。

## IsGattling 状态机窗口

`0x00737063–0x00737140` 进一步确认 `IsGattling` 是运行时状态机入口：

- 读取类型对象 `+0xCD5`；非零时根据动作码 `ebp`（0、2、3、4 等）调用 `0x0070DE70` 或 `0x0070E000`。
- 随后调用 `0x0070DDF0` 获取状态/计时结果；结果大于 0 时递增实例字段 `this+0x148`。
- 相同逻辑在多个分支重复，表明它是跨帧计时/动作推进，而非一次性武器选择标志。
- 该窗口没有直接出现 Infantry 专属判断；因此原版具备可复用的 Gattling 状态推进机制，但要让步兵表现为盖特林，需要确认步兵射击入口是否能传入这些动作码并绑定相应序列/武器配置。

## rea-clean 状态

工作区 `rea-clean` 源码包版本为 6.5.0，当前通过 `npx` 诊断/注册的是 6.7.0；两者不能混合作为同一运行时。`rea-clean` 本身包含 Ghidra/IDA provider 适配代码，但本机缺少实际 Ghidra/IDA 引擎，故当前不能启动 native provider。待 Ghidra ZIP 完整后，应使用已注册的 6.7.0 REA MCP 与该版本 provider，不直接把源码目录当作已运行引擎。

## 当前功能矩阵审计（本轮）

- 盖特林：字段加载、动作分支、跨帧计时均已由字节窗口证实；“Infantry 直接启用完整盖特林表现”仍未证实。
- 部署后移动：destination 有效性和部署态动作迁移已证实；部署态 locomotor 持续移动尚未证实。
- 护盾：规则字符串/超级武器相关线索存在；Infantry 受伤分流、护盾 HP、特效和序列化链未证实。
- 装弹：类型字段和通用实例弹药比较/重装路径已证实；Infantry 专属调用链未证实。
- 飞行兵反隐：SensorsSight 的距离更新链已证实；Infantry + JumpJet + 隐形目标放行尚未证实。
- 多武器：双候选武器选择和目标类别分支已证实；玩家主动多槽切换未证实。
- 捡枪：当前样本未发现地面武器对象、拾取生命周期或 Infantry 武器替换/同步链，仍属新增功能。

未达到“纯 EXE 方案可直接实现全部功能”的完成条件；在 Ghidra provider 和运行时测试完成前不制作补丁。

## 纯 gamemd.exe 实现路线（基于已核验入口）

1. **盖特林步兵**：优先复用 `+0xCD5`、`0x70DE70/0x70E000/0x70DDF0` 和 `this+0x148`；在 Infantry 火控入口把动作码、武器候选和序列状态接入。需要新增/复用的状态必须进入 save/load 与联机同步。
2. **部署后移动**：在 `0x51AB5C` destination 路径和 locomotor 状态迁移处放宽 `+0x6DB` 相关限制；保留动作码 7/部署动画、碰撞占位和目标重选逻辑，不能只改 INI。
3. **装弹**：复用实例 `+0x2FC`、类型 `+0x680/+0x684` 与 `ManualReload` `+0xD24`；确认 Infantry 的 `Fire`/`Update` 调用者后再接空弹动作和重装计时。
4. **飞行兵反隐**：复用 `SensorsSight -> +0x5F0 -> 4DE7C0/4DB362/4D7300`；还需在目标可见性筛选中让 JumpJet Infantry 的隐形目标通过，并测试范围边界。
5. **多武器**：复用 `+0xE4/+0xE8` 双候选与 `0x7415A9` 路径；主动三把以上武器、捡枪和 HUD/联机同步需要新增对象字段和事件协议。
6. **护盾/捡枪**：当前没有足够原生对象生命周期证据。纯 EXE 方案必须新增对象字段、受伤分流/地面对象、点击/移动交互和序列化；在此之前不能把规则字符串当成实现基础。

该路线只描述可验证的补丁接入点，不代表已经生成或写入 EXE 补丁。

## 自动证据审计

`tools/audit_infantry_evidence.py` 已批量检查 9 个关键 byte-check 报告，共 61 条指令记录；全部 `mismatches=0`，且 SHA-256 均为当前 `gamemd.exe`：`0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`。结果保存于 `doc/gamemd_infantry_evidence_audit.json`。这只能证明地址窗口与样本字节一致，不能替代 Ghidra 函数边界或运行时验证。

## Ghidra BITS 任务目标确认

Ghidra 官方版本与下载地址：

- 官方发布页：`https://github.com/NationalSecurityAgency/ghidra/releases/tag/Ghidra_12.1.4_build`
- 官方 ZIP 直链：`https://github.com/NationalSecurityAgency/ghidra/releases/download/Ghidra_12.1.4_build/ghidra_12.1.4_PUBLIC_20260921.zip`
- 下载后放置于 `D:\Application\REA-Infantry\ghidra_12.1.4_PUBLIC_20260921.zip`；建议解压到 `D:\Application\REA-Infantry\ghidra_12.1.4`。
- Ghidra 12.1.4 要求 64 位 Java 21；Temurin 21 Windows x64 下载页：`https://adoptium.net/temurin/releases/?version=21`。建议将 JDK 安装/解压到 `D:\Application`，然后配置 `JAVA_HOME` 与 `GHIDRA_INSTALL_DIR`。
- IDA 官方产品页：`https://hex-rays.com/ida-pro/`（可从官方页面选择 IDA Free 下载；IDA Pro 需许可）。REA 需要兼容的 IDA provider/MCP，单独安装 IDA 并不意味着 REA 已连通。
- Cutter/Rizin 官方下载：`https://cutter.re/`。本机 REA Rizin 命令当前因 `ERR_REA_WINDOWS_NATIVE` 无法启动，因此尚无该引擎的分析证据。

用户已确认 `D:\Application` 是常用软件安装目录，因此 REA/Ghidra 的工作目录固定在 `D:\Application\REA-Infantry`。BITS JobId `7b29c4dc-3164-4ee8-9de1-89976b4a1642` 于 2026-10-23 复核为 `TransientError`，错误为“操作超时”，累计 7 次瞬时错误，停在 `39,028,013 / 569,649,598` 字节。其临时目标 `BIT9232.tmp` 文件头为 ZIP 本地记录 `PK 03 04`，但它不是完整归档；同目录旧文件 `ghidra_12.1.4_PUBLIC_20260921.zip` 经 Python `ZipFile` 检查报 `BadZipFile`，不得解压或使用。没有启动重复下载任务。REA 6.7.0 CLI 可运行，但 provider 检查显示 Ghidra 未配置且当前找不到可用 `java.exe`。用户表示可自行下载压缩包；收到完整 ZIP 后先校验 CRC，再配置 Java/Ghidra 与 REA provider。`rea-clean` 源码为 6.5.0，只作实现参考，不与 6.7.0 runtime 混用。

## 2026-10-23 类布局交叉索引与原生状态复用评估

### Gattling 多阶段加载与 Infantry Ammo 候选窗口

当前样本的字节校验反汇编显示，`0x714016–0x71402A` 从规则数据读取 `IsGattling` 并写入类型对象偏移 `+0xCD5`；`0x714030` 附近读取阶段数量，`0x71407E–0x714111` 在 Gattling 与阶段数大于 1 的条件下解析多阶段配置。运行时窗口 `0x737063–0x737140` 还包含与 Gattling 阶段状态相关的更新。由此可确认样本包含多阶段加载和运行时链；Infantry 类型是否经过该 loader、其射击调用是否推进阶段仍未确认。

在 `0x5200B0` 附近的 Infantry 更新候选窗口中，反汇编访问 Infantry 实例偏移 `+0x2FC`，并在条件路径引用类型偏移 `+0x684` 回填弹药值。这支持 Ammo 回填逻辑位于 Infantry 更新路径中的判断，但窗口尚未证明函数完整边界、计时器 `+0x6D4` 的精确语义或 `Reload`/`ManualReload` 的完整行为；这些仍需 Ghidra 交叉引用或运行时证据。

已找到直接调度证据：`0x0051BF0B` 的 `call 0x005200B0` 位于 Infantry 更新代码窗口，调用者将 Infantry 对象指针作为 `this` 传入。`0x005200B0` 读取 `this+0x6D4` 并依条件递减；计时到期且 `this+0x2FC` 为零时，经虚表 `+0x2AC` 的布尔结果门控，把 `type+0x684` 写回 `this+0x2FC`。因此 Ammo 回填是 Infantry 更新路径中直接可见的行为。计时字段的确切规则语义以及它是否覆盖所有 `Reload`、`EmptyReload`、`ManualReload` 情形仍未证实。

Gattling 运行时窗口 `0x00737063–0x00737140` 从对象 `+0x6C4` 取得类型，通过虚表 `+0x84` 再检查类型 `+0xCD5`，之后调用 `0x70DE70`、`0x70E000`、`0x70DDF0` 阶段辅助路径，并在条件满足时递增对象 `+0x148`。这段代码按共享 Techno 对象/类型接口工作。相同布局头文件显示 `InfantryClass` 继承 `FootClass`，并列出 Infantry、Foot、Techno 的 vtable 地址；但我们尚未从当前 EXE 虚表内容确认 Infantry 调度会到达这一具体状态机入口。因此 Infantry 复用 Gattling 仍是可行性判断，不是已验证结论。

byte-check `doc/gamemd_infantry_gattling_ammo_extension_bytecheck.json` 覆盖 loader、多阶段运行时，以及 Infantry 更新调用和 Ammo 回填窗口，共 32 条反汇编指令记录，`mismatches=0`。这确认字节身份，不自动确认函数命名或语义。

REA 6.7.0 CLI 能启动，但当前 Ghidra 未配置、Java 21 不可发现；REA `execute-rizin-command` 也返回 `ERR_REA_WINDOWS_NATIVE`，因此本次没有伪称获得 Ghidra/Rizin 反编译结果。为推进静态工作，使用 `Ares/small_Ares/yrpp4ida.h` 对照当前样本的反汇编偏移。该头文件是类布局/字段索引证据，不替代目标 EXE 的伪代码或运行时证据；任何具体字段映射仍以本文件已 byte-check 的写读偏移为主。

- `TechnoClass` 定义包含 `CurrentGattlingStage`（约 9186 行）、`ForceShielded`（约 9203 行）、`ReloadTimer`（约 9213 行）与 `Ammo`（约 9264 行）。这表明步兵基类对象布局中存在可复用的盖特阶段、强制护盾状态、装弹计时和弹药字段候选。原版 EXE 已确认 Gattling 状态链和通用 Ammo/Reload 路径；Infantry 是否进入各自的阶段更新、护盾伤害分流仍需从真实调用图确认。
- `TechnoTypeClass` 包含 `SensorsSight`、`InitialAmmo`、`Ammo`、`Reload`、`EmptyReload`、`ReloadIncrement`、`DeployFireWeapon`、`DeployFire`、`MobileFire`（约 9614–9655 行）。规则键与加载偏移已在本报告其他节中 byte-check；尚需追踪 InfantryType loader 和传感器/火控消费者，不能从字段存在直接推导规则可用。
- `InfantryClass : FootClass` 自有类型指针、当前 `SequenceAnim`、恐慌计时、爬行状态和 `ShouldDeploy`；其虚表在 `FootClass` 后新增 `IsDeployed`、`PlayAnim`（约 11103–11124 行）。`InfantryTypeClass` 含序列指针与 `Deployer`、`DeployedCrushable`（约 11127–11167 行）。结合序列表中的 `Deploy/Deployed/DeployedFire/DeployedIdle/Undeploy/SecondaryFire`，部署移动有原生状态/动画入口可研究，但移动仍需协调 destination、locomotor、占格和开火门控。
- 低改动优先级候选：让步兵进入原生 Gattling stage 更新；复用 Ammo/Reload；放宽 deployed 的 destination/locomotor 条件；将 JumpJet 步兵纳入 SensorsSight 与隐形筛选链。高改动候选：护盾吸收/受伤特效需确认 damage 路径及现有 `ForceShielded` 语义；捡枪需要物品实体、拾取判定、冲突处理、销毁、存档和联机同步，当前没有证据显示存在原生地面武器生命周期。

本轮运行 `tools/audit_infantry_evidence.py` 复核 9 份报告、61 条指令记录，全部 `mismatches=0`，SHA 均匹配当前 gamemd.exe `0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`。

另新增 `tools/export_infantry_crossrefs.py` 与输出 `doc/gamemd_infantry_crossrefs.json`，对完整反汇编文本中的关键字段位移建立可复现的读写候选索引。抽样结果：Infantry 状态字节 `+0x6DB` 命中 25 条（构造写入与目的地/火控读取均出现）；火控 latch `+0x68D` 命中 21 条；类型 `IsGattling +0xCD5` 命中 34 条读取；`SensorsSight +0x5F0` 命中 20 条，含类型加载写和传感器运行时读；类型 Ammo 阈值 `+0x684` 命中 75 条；实例 Ammo `+0x2FC` 命中 157 条（排除 ESP 栈局部访问）；ManualReload `+0xD24` 命中 6 条。计数是反汇编文本中的操作数位移匹配，不是函数/对象类型归属证明；字段名仍是由布局头文件和已核验规则加载链提供的注释提示。

### Gattling 类型定义的进一步核对

头文件 `Ares/small_Ares/yrpp4ida.h` 的 `TechnoTypeClass` 段还明确列出 `Sensors`、`IsGattling`、`WeaponStages`、`WeaponStage[6]`、`EliteStage[6]`、`RateUp`、`RateDown` 和 `ManualReload`（约 9727–9763 行）；`TechnoClass` 段列出 `CurrentGattlingStage`、`GattlingValue`、`GattlingSoundController` 与播放状态（约 9186、9334–9338 行）。与当前 EXE 中已 byte-check 的 `IsGattling +0xCD5` 读取、Gattling 运行时分支 `0x737063–0x737140` 及火控公共入口相结合，结论从“只有可复用状态候选”提高为：**原版数据模型和运行时确实包含多阶段 Gattling；把 InfantryType 配置成盖特步兵属于高度可行的复用方向，可能不需要新增盖特阶段实例字段。** 尚缺的决定性验证是完整类型加载器/类别分派以及 Infantry 射击路径是否到达阶段推进函数；故当前不能保证仅改规则就能用，也不应把 Ares/Phobos 扩展标志当成原版支持证明。


## ?? EXE ?????????????????

???? PE ???? `doc/gamemd_infantry_vtable_probe.json`??????? SHA-256?Infantry ???? `0x517ACC` ???? `0x7EB058`?Unit ???? `0x73543A` ?? `0x7F5C70`??????? `+0x4E8/+0x4EC` ??? `0x4DE7B0/0x4DE940`??????????????????????????????????????

??? `0x736DF0?0x737140` ???? Techno ?????????????????????????????????? `this+0x6C4`????????? Unit ?????Infantry ?????? `+0x6C0`?`+0x6C4` ??????????? `0x736DF0` ????? `0x7365E1`?? Infantry ?? `0x51BF59` ?? `0x5206B0`???????? Unit ????????? Infantry???? Gattling ????????????????

???????????? byte-check ????? 21 ??? 32???????????????????????????????????? 21 ?????????? 50 ???????????????? 50 ??????
