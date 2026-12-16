# Infantry 护盾、铁幕与受伤特效：当前 EXE 证据

日期：2026-10-29。目标样本 `gamemd.exe` SHA-256：`0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`。本专题只读当前 PE；没有改写 EXE、没有运行游戏、没有使用外部 DLL。当前样本带有扩展节，结论只针对这个样本。

## 结论先行

在本轮已审计的步兵受伤、计时和状态路径中，当前 EXE 已有可复用的 **铁幕/ForceShield 无敌状态和受击效果路径**；这些路径没有出现独立“护盾生命值/护盾容量/护盾破裂”字段或步兵专属可消耗护盾对象。未审计的其他扩展路径仍是未知。

- `Infantry vtable +0x154 = 0x522600` 是步兵的 IronCurtain 接口；它通过 Infantry `+0x16C` 的 ReceiveDamage 入口施加一次特殊伤害流程。它没有直接写入护盾容量，也没有在本函数设置防护计时。
- `Infantry vtable +0x160 = 0x41BF40` 是 `IsIronCurtained` 类计时谓词：读取 `instance+0x18C`、`+0x194` 与当前帧 `0xA8ED84`，返回剩余时间是否大于零。该状态是时间型无敌，不是可消耗护盾。
- 通用伤害函数 `0x701900` 先调用受害者 `+0x160`。在非 IgnoreDefenses 且伤害为正时，如果该谓词为真，直接把伤害写为 0 并返回；这证明当前样本存在“完全免伤”分支。
- `ForceShield` 参数在通用设置函数 `0x70E2B0` 中会把 `instance+0x1C4` 置为 1。伤害函数的 `0x701A5C..0x701AA0` 读取该字段，并调用 `0x48A620` 生成受击/效果对象；ForceShield=1 选择效果参数 6，普通状态选择 1。该路径仍然没有减去独立盾值。
- `0x70E5A0` 是由 Techno 更新链 `0x6F9EAF -> 0x70E5A0` 调用的阶段机：先以 `+0x160` 为门，按 `instance+0x1A4` 阶段重设色调计时 `+0x198/+0x1A0`，并在部分阶段读取核心无敌计时 `+0x18C/+0x194` 的剩余值。它为已有铁幕/ForceShield视觉状态提供持续更新。

因此，“给步兵加现有铁幕式短时无敌”是已有 EXE 能力的可行方向；“护盾吸收若干点伤害、耗尽后破裂、独立动画和联机同步”需要新状态、受伤分流、存档与网络事件，当前没有证据证明仅靠 INI 可以实现。

## 1. vtable 槽位和步兵入口

当前 Infantry vtable `0x7EB058` 的相关槽位如下，均由当前 PE 指针直接读取：

| 槽 | 目标 | 解释边界 |
|---|---:|---|
| `+0x154` | `0x522600` | Infantry IronCurtain 实现（由 ObjectClass 虚函数顺序对应） |
| `+0x158` | `0x70E340` | 记录当前帧与持续时间的计时写入 |
| `+0x15C` | `0x70E300` | 另一种计时初始化/覆盖路径 |
| `+0x160` | `0x41BF40` | `IsIronCurtained` 型剩余时间判断 |
| `+0x164` | `0x6F7970` | 相邻 ObjectClass 接口，未在本专题命名 |
| `+0x168` | `0x7012C0` | 相邻 ObjectClass 接口，未在本专题命名 |
| `+0x16C` | `0x517FA0` | Infantry ReceiveDamage 实现 |

`0x522600` 读取 type `+0xA0`，读取全局规则对象 `0x8871E0 + 0xFA8` 的 Warhead 指针，再调用当前对象 vtable `+0x16C`。它转发第二个参数（来源玩家指针）作为攻击来源，并传入 `IgnoreDefenses=1`；第一个参数 duration 和第三个参数 ForceShield 未读取。它触发受伤流程，但本轮未证明最终一定死亡。

根据 `0x41BF40` 的真实指令，等价伪代码为（不是逐字反汇编）：

```text
duration = [ecx+0x194]
start = [ecx+0x18C]
remaining = duration
if timer start != -1:
    elapsed = current_frame - start
    remaining = duration - elapsed (clamped at 0)
return remaining > 0
```

布局参考中的命名是 IronCurtainTimer/IronTintTimer/IronTintStage；本样本的直接证据确认核心无敌计时使用 `+0x18C/+0x194`。色调计时使用 `+0x198/+0x1A0`，二者不是同一计时器。

## 2. 普通伤害如何被无敌状态拦截

`0x701900` 是当前 Techno/Infantry 共享受伤流程的一条实现路径。其起始阶段将伤害缩放后写回指针 `[pDamage]`，然后：

1. 调 vtable `+0x160`（当前 Infantry 指向 `0x41BF40`）。
2. 若返回真、`IgnoreDefenses` 为 0、伤害原始符号为正，读取 `instance+0x1C4`。
3. `+0x1C4 == 1` 时选择效果参数 6，否则参数 1。
4. 将当前坐标、受伤量和两个标志传给 `0x48A620`，随后把 `[pDamage]` 写为 0 并返回。

若 `IgnoreDefenses != 0`，或伤害为负，或 `+0x160` 返回假，则跳过该“完全免伤”分支，继续执行普通伤害处理。`0x701900` 后续还会调用 `0x6FB080` 等弹药/准备度相关逻辑；本专题没有把未执行的尾部当作已验证。

局部 CPU 仿真用合成对象验证了以下条件：铁幕计时未过期时，正伤害被清零；ForceShield 标志只改变传给 `0x48A620` 的效果参数（1→6），不会改变为“扣除护盾值”；IgnoreDefenses 或负伤害会绕过该拦截；计时过期或持续时间为 0 时不拦截。

## 3. 视觉/阶段更新是真实调用链的一部分

`0x70E5A0` 的 Ghidra 只读导出显示：

- 入口先调用 vtable `+0x160`，假则把阶段 `+0x1A4` 清零。
- 阶段 0→1 记录当前帧到 `+0x198` 并设置短时计时；阶段随后依次写 2、3、4……10。
- 多个阶段重新写 `+0x198`、`+0x19C`、`+0x1A0`，并改变 `+0x1A4`；这些字段组成闪烁/色调阶段机。
- Techno 更新片段 `0x6F9E50` 在 `0x6F9EAF` 调用它；该调用已由现有 reload 专题的 1,687 条指令导出覆盖。

这证明当前 EXE 有持续的铁幕/ForceShield效果状态机，但没有证明它会绘制任意新的 Infantry 护盾球。对 `0x705E00/0x706640` 的调用只确认它们被多个绘图路径调用；它们与 `+0x70E380` 色调读取的关系仍需完整渲染参数追踪，不能仅凭函数名声称有护盾特效。

## 4. 受伤时的弹药/准备度副作用

Infantry `+0x16C = 0x517FA0` 进入 `0x4D7330`，随后通用伤害逻辑 `0x701900` 在 type `+0x6B1 = DamageReducesReadiness` 为真时：

- 用 type `+0x6B4 = ReadinessReductionMultiplier`、受伤量和 type `+0x684 = Ammo` 计算新的 `instance+0x2FC`；
- 伤害导致弹药/准备度下降后，调用 `0x6FB080` 重设下一次装填计时。

这不是护盾吸收，而是现有受伤与装弹系统耦合。规则键的加载证据和字段偏移见主代理的 `gamemd_infantry_reload_rules_followup_20261029.json`；本专题不重复定义这些规则。

## 5. 纯 EXE 扩展可行性与边界

### 可复用能力：铁幕式无敌

可以在 EXE 内部新增一个按 InfantryType 或实例标志选择的分支，复用 `+0x18C/+0x194` 计时、`+0x1C4` ForceShield 标志、`+0x160` 免伤门和 `0x70E5A0` 阶段机。实现必须同时覆盖构造初始化、`IronCurtain`/取消路径、伤害拦截、效果绘制、存档和联机同步。现有 `0x522600` 自身不适合作为“护盾容量”实现，因为它只是把固定 type 数值送入受伤流程。

### 真正可消耗护盾：当前需要新增状态

若目标是 ShieldHP/ShieldMax/Recharge/BreakEffect，当前 EXE 直接可用的状态槽只发现时间计时和阶段字段，没有证明存在闲置整数可安全占用。纯 EXE 方案需要：

1. 在扩展节或现有空闲代码/数据区增加实例字段与 type 字段；
2. 明确原始伤害、护甲缩放、距离/弹头换算及免伤的优先级后选择扣盾接入点；不能未经验证地把扣盾固定插在 `0x701900` 最早入口；
3. 在 `0x70E5A0` 或独立更新处实现恢复计时和阶段效果；
4. 在 `0x517FA0`、析构/转移、保存/读取、联机事件中同步字段；
5. 明确 IgnoreDefenses、铁幕、辐射、死亡武器和 ForceShield 的优先级，避免已有“完全免伤”路径绕过或重复扣盾。

这仍是设计方向，尚未写补丁。外部 DLL 不需要作为最终形态，但需要把所有新机器码和数据都放进 `gamemd.exe`，并完成单机、存档与联机回归。

## 6. 证据、仿真与限制

主要证据：

- `gamemd_infantry_shield_followup_entry_20261029.json`：步兵 IronCurtain/ReceiveDamage 入口、vtable 槽。
- `gamemd_infantry_shield_followup_slots_20261029.json`：完整相关槽位与目标。
- `gamemd_infantry_shield_followup_techno_damage_20261029.json`：`0x701900` 受伤流程 CFG。
- `gamemd_infantry_shield_followup_invulnerability_20261029.json`：免伤计时函数、状态效果辅助函数。
- `gamemd_infantry_shield_followup_timer_effect_20261029.json`：计时写入与效果对象创建片段。
- `gamemd_infantry_shield_followup_state_machine_20261029.json`：Ghidra字节核验，1,561 条指令、0 mismatch。
- `gamemd_infantry_shield_followup_ghidra_20261029.txt`：5 个现有数据库函数的只读伪代码/字节。
- `gamemd_infantry_shield_followup_emulation_20261029.json`：14/14 合成CPU用例通过。

仿真明确声明：ReceiveDamage 入口使用桩捕获参数；受伤函数从已知分支进入，未执行完整前置伤害变换和尾部死亡逻辑；`0x48A620` 仅捕获效果参数；没有真实游戏、保存/读取、联机或自然可达性证明。

未证明事项：

- `ForceShielded(+0x1C4)` 的完整生命周期和所有写入点；
- 0x48A620 生成的具体动画/粒子资源；
- Infantry 绘图是否在所有帧都显示 ForceShield 特效；
- 存档字段、联机事件和规则配置能否直接承载新 ShieldHP；
- 真实受伤、死亡、辐射、铁幕叠加顺序。
