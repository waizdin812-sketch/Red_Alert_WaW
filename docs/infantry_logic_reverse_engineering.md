# `gamemd.exe` 步兵逻辑逆向与扩展评估

## 结论摘要

步兵不是一个从架构上被“阉割”的独立单位系统。它继承 `FootClass` 和 `TechnoClass`，因此共享移动、目标、伤害、武器对象、护盾扩展和存档框架；但它的开火、卧倒、部署和动画推进由 `InfantryClass` 的专用状态机控制。坦克的 Gatling 逻辑依赖通用 `TechnoClass` 的多武器/炮塔流程，步兵则在若干关键位置重新选择武器并按 `Sequence` 帧开火，这正是功能差异的主要来源。

可以直接落地的功能包括护盾、速度倍率/卧倒速度、自动部署、独立开火位置和多武器基础选择。真正的手动换武器、部署后移动、保持原 Infantry 类型的部署形态，以及完整复用 Gatling 炮塔状态机，需要改动多个相互耦合的状态机，风险明显更高。

## 证据边界

本轮分析对象为工作区中的 `gamemd.exe`，已记录 SHA-256：

`e438cd602f7ad03ea1bec4be9b9ae057766d14d168a6f69e869caed30b5dbf41`

二进制地址来自 GNU `objdump -d -Mintel`；Ares/Phobos 源码用于名称、结构和 hook 语义对照。关键原始反汇编已保存为 `docs/evidence_infantry_firing_0x520600.txt`、`docs/evidence_infantry_deploy_0x520b20.txt`、`docs/evidence_infantry_speed_0x521d50.txt`、`docs/evidence_infantry_update_damage_0x518000.txt`、`docs/evidence_infantry_damage_mutation_0x518300.txt`、`docs/evidence_infantry_action_0x51e000.txt`、`docs/evidence_infantry_gatling_speed_0x51d800.txt` 和 `docs/evidence_infantry_gatling_firing_0x520a80.txt`。REA/`rea-clean` 本轮仍未能运行：依赖锁文件标记缺失，`npm ci` 卡在 `idealTree buildDeps`，compiled runtime 也不存在。因此本文不把任何结果称为 REA Evidence，也不把源码对照误写成运行时调用图。后续若恢复 REA，应在同一 SHA-256 文件上重新建立 Evidence 并复核下列地址。

## 对象层级与职责

### `InfantryTypeClass`

构造入口约为 `0x5236A0`，Ares/Phobos 类型扩展 hook 在 `0x52473F`。原生类型保存 `OccupyWeapon`、`EliteOccupyWeapon`、`FireUp`、`FireProne`、`SecondaryFire`、`SecondaryProne`、`Sequence`、`Crawls`、`Deployer`、`DeployedCrushable`、`JumpJetTurn` 等字段。它描述规则和动画，不保存某个实例当前的全部战斗状态。

Phobos 的 `InfantryTypeExt`（`Phobos/Phobos/src/Ext/InfantryType/Body.h`）增加 `ProneSpeed`、`InfantryAutoDeploy`、站立/卧倒/部署的 primary/secondary FLH、每个 burst 的 FLH、陆地序列限制和 `DefaultDisguise`。这些扩展不改变原生对象布局。

### `InfantryClass`

构造入口约为 `0x517A50`，Phobos 扩展 hook 在 `0x517A60`；类型指针位于对象约 `+0x6C0`，实例扩展由 `InfantryExt` 保存。原生实例状态包括 `SequenceAnim`、`PanicDurationLeft`、`PermanentBerzerk`、`Crawling`、`ShouldDeploy` 和部署/播放动画虚函数。Phobos 的 `HasDeployConverted`、`HasUndeployConverted` 等状态位位于 sidecar 扩展中，因而不会破坏 ABI 或存档布局。

### 继承层

`InfantryClass` 继承 `FootClass`，绝大多数移动由 `FootClass` 处理：`MoveTo`、`StopMoving`、`FindPath`、`UpdatePathfinding`、`GetCurrentSpeed`、`SetSpeedPercentage`、`Locomotor`、路径方向、占格、等待阻塞和路径延迟。护盾则由通用 `TechnoExt` sidecar 处理。因而“步兵移动鬼畜”通常不能只看 Infantry 的动画代码。

## 每帧逻辑模型

可由源码和 hook 拼出的实际流程如下：

1. `FootClass` 根据任务、目标和路径更新 locomotor、当前 cell、速度百分比和阻塞等待。
2. `InfantryClass` 更新当前 sequence、卧倒/爬行/部署状态以及目标交互。
3. 步兵专用 `FiringAI` 在 `0x5206D2–0x520AD9` 保存候选 weapon index，调用 `GetFireError`，判断 secondary/crawling，并用 `FireUp + burst delay` 与动画帧比较。
4. 到达开火帧后调用通用 `Fire`；武器对象、弹头、弹丸和伤害仍走 `TechnoClass`/`WeaponTypeClass` 路径。
5. `TechnoExt` 更新护盾、附加效果、Gattling 速率和存档扩展状态。

这解释了为什么更换一个 `SecondaryFire` 字段不能自动得到任意多武器：候选武器的选择、secondary 判断、卧倒序列和开火时序分散在多个分支。

## 武器选择与 Gatling 差异

### 原生/Phobos 证据

`Phobos/Phobos/src/Ext/Infantry/Hooks.Firing.cpp` 的关键 hook 为：

- `0x5206D2`：保存 weapon index、`IsSecondary` 和 `FireError`；
- `0x520888`、`0x520968`：按选定武器判断 secondary；
- `0x5209AF`：按 sequence 帧和 burst delay 决定发射；
- `0x520AD9`：只有 `Type->IsGattling` 时才更新 Gatling rate；
- `0x520AD2`：无目标时降低 Gatling rate。

通用 `TechnoClass` 多武器 hook 位于 `0x6F3339`、`0x6F3360`、`0x6F33CD`、`0x6F3428`、`0x6F36DB`。它支持 `MultiWeapon`、强制武器、反空/反盾选择和 Gatling stage，但步兵的 firing AI 仍有独立入口。因此步兵并非完全不能使用多武器；限制在于专用 AI 可能再次覆盖通用选择结果。

部署武器路径在 `0x5218F3`、`0x5223B3`、`0x6F7666` 附近。Phobos 的 wrapper 在 `DeployFireWeapon == -1` 时调用 `SelectWeapon(Target)`，否则取固定部署武器。这证明“只能靠基因突变换步兵”是原版状态机的使用限制，而不是 `WeaponTypeClass` 本身不支持切换。

### 可实现方案

低风险方案是启用 Phobos `MultiWeapon`，并保证 Infantry 专用 `FiringAI` 使用同一个 weapon selector。手动切换需要在 `InfantryExt` 保存当前 index，再让普通、卧倒、部署、进入建筑前的检查都读取它；还要处理无弹药、反空、护盾兼容和 burst 重置。不能只替换 `SecondaryFire` 或只 hook `SelectWeapon`。

### 关于“步兵没有 Gatling”

这个说法需要精确化。原版/Phobos 的 Infantry firing 路径确实检查 `Type->IsGattling`：`0x520AD2` 无目标时降低速率，`0x520AD9` 在 `OK/FACING/REARM/ROTATING` 等结果下调用 `GattlingRateUp/Down`。相同路径还维护通用 `TechnoClass` 的 `CurrentGattlingStage`、`GattlingValue`；Phobos 的通用 `TechnoClass_WhatWeaponShouldIUse_Gattling`（约 `0x6F3432`）按 stage 计算武器索引。因此步兵可以共享 Gatling 的阶段/速率和武器索引机制。

差异在于 Infantry 的开火仍由 `SequenceAnim`、`FireUp`、`Crawling` 和 `InfantryClass::FiringAI` 驱动；它没有坦克 Unit 那种炮塔朝向、炮塔旋转动画和 Unit 专用 firing loop。把 Infantry 配成 `IsGattling` 不会自动生成坦克式炮塔表现，也不能保证所有步兵序列都包含对应的 stage/开火帧。完整 Gatling 化仍需增加 stage、朝向、rotation/rearm 和序列同步，属于高风险重写，不建议作为第一阶段。

## 部署状态机与“部署后不能动”

原生状态由 `ShouldDeploy`、`IsDeployed()`、`IsDeploying`、`Sequence::Deploy/Undeploy`、`DeployFireWeapon` 和 `DeployedCrushable` 共同决定。Phobos 在 `0x520B3E`、`0x520B99` 将部署/解除部署转换为 `Convert_Deploy`/`Convert_Undeploy` 类型，在 `0x520E75` 重置转换标志；自动部署入口在 `0x522373`。

因此现有“部署形态”经常是类型转换，而不是一个只改变动画的布尔值。转换可同时改变武器、速度、占格、护盾类型和可碾压属性。`ShieldClass::SyncShieldToAnother` 已专门处理 `DeploysInto/UndeploysInto` 的护盾迁移。

要实现部署后移动，必须先验证 `IsDeployed()` 对 `MoveTo`、`CanDeployNow`、`UpdatePosition` 和 locomotor 的实际分支；当前证据能确认部署状态机与动画/类型转换相连，但尚未证明引擎在某个唯一位置禁止移动。仅跳过部署动画锁定可能导致 cell occupation、路径和动画帧不同步。较安全的实验实现是保留类型转换，给部署类型配置允许移动的 locomotor/速度，并逐项验证占格和解除部署；保持原 Infantry 类型同时可移动属于中高风险。

## 速度过高导致的异常

Phobos 在 `0x521D94` 的 hook 读取 `InfantryTypeExt::ProneSpeed`，以 `Crawls` 和全局规则选倍率，然后把 `currentSpeed` 乘上该倍率并跳回 `0x521DC5`；该 hook 本身没有速度上限或 cell 步进限制。`FootClass` 虚函数表明确包含 `MoveTo`、`StopMoving`、`GetCurrentSpeed`、`SetSpeedPercentage`，类字段还包括 `PathDelayTimer` 和 `PathWaitTimes`；`FindPath`、`UpdatePathfinding` 分别进入 `0x4CBBA0`、`0x4D3920`。因此实际移动受 locomotor、FootClass 路径/占格和 Infantry 速度修正共同影响。

高速鬼畜的可能机制包括：一帧跨越多个 cell 导致占格/寻路滞后；路径延迟被整数截断；动画帧推进速度与逻辑移动不同步；碰撞阻塞反复重算；卧倒/部署状态另有速度倍率。这些是结合接口和移动架构的机制推断，不是当前反汇编已证明的单一根因。修复应在实际返回速度与 locomotor 位置积分边界设置经测量的上限，并避免只限制 INI 数值却遗漏 veterancy、House multiplier、附加效果或 prone multiplier。分别测试普通、爬行、部署、受伤、EMP、冰冻和运输状态；需要记录每帧坐标、cell、path delay、占格变化和动画帧，才能判定问题落在哪一层。

## 护盾

这是当前最成熟的扩展点。`TechnoExt` 含 `std::unique_ptr<ShieldClass> Shield` 和 `CurrentShieldType`；`TechnoExt::InitializeState` 根据 `TechnoTypeExt::ShieldType` 创建护盾。`ShieldClass::ReceiveDamage` 处理吸收、穿透、护甲倍率、弹头效果、破裂、修复和 respawn；类本身实现 `Save/Load`。Warhead 扩展提供附加、移除、影响、穿透、破裂、重生和自愈类型列表。

因为 Infantry 是 `TechnoClass`，真实护盾不需要基因突变，也不需要修改 `InfantryClass` 布局。应确认目标 Phobos 版本是否对 InfantryType 过滤 `ShieldType`；若有过滤，只需调整初始化资格。部署类型转换时必须调用并验证 `SyncShieldToAnother`，避免护盾丢失或重复创建。

## 受伤、死亡与“基因突变换人”

步兵的受伤入口仍是通用 `TechnoClass::ReceiveDamage`，Phobos 在 `0x701900` 插入护盾处理；随后 Infantry 专用区域 `0x518434`、`0x518505` 只处理死亡动画、运输中的死亡表现和非人类随机死亡序列等步兵表现。`InfantryClass` 原生字段 `PanicDurationLeft`、`PermanentBerzerk` 说明受伤还可能改变恐慌/狂暴状态，但这些状态不等于类型替换。

“基因突变”之所以常被用来实现换武器，是因为它走的是完整的对象/类型转换路径：新对象类型可以同时带来新的 `WeaponStruct`、序列、速度、护甲和动画，而不是在一个 Infantry 实例里安全地替换当前 weapon index。Phobos 的 `TechnoExt::ConvertToType(FootClass*, TechnoTypeClass*)` 也被部署转换、附加效果和其他自动转换复用；转换会涉及扩展状态迁移，护盾还需显式 `SyncShieldToAnother`。因此换类型是可行但语义很重的兼容方案，真正的武器切换应留在同一 Infantry 实例的 selector/firing AI 中。

## 存档、联机和兼容性

优先使用 `InfantryExt`、`InfantryTypeExt`、`TechnoExt` sidecar 保存新增状态。不要向原生 `InfantryClass` 追加字段，也不要让当前 weapon index、部署锁或护盾状态进入未扩展的原生网络包。护盾已经有 Phobos 序列化；手动武器 index 和非转换部署状态若新增，必须加入扩展存档并处理旧存档缺省值。多人模式需双方使用同一扩展协议；否则应禁用新状态或拒绝连接。

## 功能优先级与风险

| 功能 | 入口/实现 | 风险 | 建议 |
|---|---|---:|---|
| 真实护盾 | `TechnoExt` + `ShieldClass` | 低 | 第一阶段实现 |
| 速度倍率/卧倒速度 | `0x521D94`、FootClass | 低到中 | 加速度上限与状态测试 |
| 自动部署/部署动画 | `0x520B3E`、`0x520B99`、`0x522373` | 低到中 | 使用现有转换机制 |
| 多武器基础选择 | `0x6F36DB`、`0x5206D2` | 中 | 统一 selector |
| 手动武器切换 | InfantryExt + firing AI | 中到高 | 先做单机、保存后再联机 |
| 部署后移动 | FootClass + deploy state | 中到高 | 先保留转换类型 |
| 完整 Gatling infantry | Techno/Infantry 状态机 | 高 | 不作为首期目标 |
| 修改原生布局/重写 locomotor | ABI/pathfinding | 很高 | 避免 |

## 推荐实施和验证顺序

1. 用现有 Phobos 配置验证 Infantry ShieldType、护盾伤害、破裂、自愈、保存/读取和部署转换迁移。
2. 加入速度上限和状态日志，覆盖普通、卧倒、部署、受伤、EMP、冰冻、阻塞和地图边缘。
3. 让 `SelectWeapon`、部署武器 wrapper 和 `InfantryClass_FiringAI` 共享一个可测试的 weapon selector；先实现 AI 自动切换。
4. 再加入玩家手动切换，并序列化当前 index，验证目标切换、重生、基因突变、运输和类型转换。
5. 最后实验部署后移动；先用转换后的部署类型，确认占格、路径、动画、护盾和解除部署，再考虑不转换类型的方案。

每项验证都应记录游戏版本、配置、复现步骤、日志和存档前后状态。REA 恢复后，应为 `0x517A50`、`0x520600–0x520Bxx`、`0x520B3E–0x520E75`、`0x521D94` 及 `0x51A000–0x51Bxxx` 建立 Evidence，并把源码 hook 地址与真实 caller/xref 分开标注。
