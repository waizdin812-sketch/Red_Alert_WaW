# AI 触发权重机制深度分析

> 基于 `gamemd_359.exe` 引擎逆向，参考 Ares / YRpp / Phobos 平台源码

---

## 一、核心数据结构

每个 AI 触发（`AITriggerTypeClass`）有三个权重字段：

| 字段 | 类型 | 含义 |
|---|---|---|
| `Weight_Current` | `double` | 当前权重，运行时动态变化 |
| `Weight_Minimum` | `double` | 权重下限，来自 INI 配置 |
| `Weight_Maximum` | `double` | 权重上限，来自 INI 配置 |

抽签池本质是 `DiscreteDistributionClass<AITriggerTypeClass*>`，以 `Weight_Current` 为权重进行加权随机抽取。

---

## 二、动态权重机制

`RulesClass` 中有三个关键配置：

- `AITriggerSuccessWeightDelta`：触发成功时权重增量（默认 0.02）
- `AITriggerFailureWeightDelta`：触发失败时权重减量（默认 0.01）
- `AITriggerTrackRecordCoefficient`：历史记录系数

对应引擎函数：

```
RegisterSuccess()  @ 0x41FD60  → Weight_Current += SuccessDelta，clamp 到 [Min, Max]
RegisterFailure()  @ 0x41FE20  → Weight_Current -= FailureDelta，clamp 到 [Min, Max]
```

**关闭动态权重**（`AITriggerSuccessWeightDelta=0` / `AITriggerFailureWeightDelta=0`）后，`Weight_Current` 在整局游戏中固定不变。

---

## 三、进入抽签池的条件

触发进入抽签池的唯一入口是 `ConditionMet(CallingHouse, TargetHouse, EnoughBaseDefense)` @ `0x41E720`，需同时通过以下所有检查：

1. `HouseClass::AITriggersActive == true`（全局 AI 触发开关）
2. `AITriggerTypeClass::IsEnabled == true`（触发自身启用状态）
3. 当前游戏难度匹配 `Enabled_Easy` / `Enabled_Normal` / `Enabled_Hard`
4. `OwnerHouseType` / `HouseIndex` / `SideIndex` 阵营匹配
5. `TechLevel` ≤ AI 当前科技等级
6. 若 `IsForBaseDefense == true`，则基地防御不足时才激活
7. **核心条件**：根据 `ConditionType` 执行具体判断（见第四节）

---

## 四、全部 8 种条件类型详解

枚举定义（`GeneralDefinitions.h`）：

```cpp
enum class AITriggerCondition : int {
    Pool          = -1,
    AIOwns        =  0,
    EnemyOwns     =  1,
    EnemyYellowPower =  2,
    EnemyRedPower =  3,
    EnemyCashExceeds =  4,
    IronCharged   =  5,
    ChronoCharged =  6,
    NeutralOwns   =  7
};
```

### `-1` Pool（无条件入池）

- **判断逻辑**：直接返回 `true`，无任何检查
- **退出条件**：永远不退出
- **关闭动态权重的风险**：低。无前提条件，队伍随时可创建，触发随时能成功

---

### `0` AIOwns（AI 自己拥有某单位/建筑）

- **判断函数**：`OwnerHouseOwns()` @ `0x41EE90`
- **判断逻辑**：检查 `CallingHouse` 拥有 `ConditionObject` 类型的单位数量，与 `Conditions[0]` 做比较（`<` `<=` `==` `>=` `>` `!=`）
- **退出条件**：AI 的对应单位被摧毁后，数量不满足比较条件，自然退出
- **关闭动态权重的风险**：低~中。单位数量随游戏流动，不会永久卡死

---

### `1` EnemyOwns（敌人拥有某单位/建筑）

- **判断函数**：`EnemyHouseOwns()` @ `0x41EAF0`
- **判断逻辑**：检查 `TargetHouse` 拥有 `ConditionObject` 类型的单位数量，与 `Conditions[0]` 做比较
- **退出条件**：敌人对应单位被摧毁后，数量不满足，自然退出
- **关闭动态权重的风险**：低~中。单位数量随游戏流动，不会永久卡死

---

### `2` EnemyYellowPower（敌人电力黄色警告）

- **判断逻辑**：检查 `TargetHouse` 的 `PowerOutput < PowerDrain`
- **退出条件**：玩家修建电厂、电力恢复后退出
- **关闭动态权重的风险**：中。触发执行失败不会改变玩家电力状态，但玩家电力状态本身会随游戏自然波动（修电厂、断电厂被炸等），不会永久卡死

---

### `3` EnemyRedPower（敌人电力红色警告）

- **判断逻辑**：与 `EnemyYellowPower` 相同，阈值更严格
- **关闭动态权重的风险**：中。同上

---

### `4` EnemyCashExceeds（敌人金钱超过阈值）

- **判断函数**：`HouseCredits()` @ `0x41F230`
- **判断逻辑**：检查 `TargetHouse->Balance` 与 `Conditions[0].ComparatorOperand` 的比较
- **退出条件**：玩家花钱后，余额低于阈值，自然退出
- **关闭动态权重的风险**：中。玩家金钱随游戏自然波动，不会永久卡死

---

### `5` IronCharged（铁幕充能完毕）⚠️

- **判断函数**：`IronCurtainCharged()` @ `0x41F0D0`
- **判断逻辑**：遍历 `CallingHouse->Supers`，找铁幕类型的 `SuperClass`，检查 `IsCharged == true`
- **退出条件**：**只有铁幕被实际发射（`SuperClass::Launch()` 被调用）后，`IsCharged` 才变为 `false`**
- **关闭动态权重的风险**：**极高**

**死锁原理**：

```
铁幕充能完毕 → 触发进池（权重 5000）
→ 被选中（概率 91%+）
→ 队伍创建失败 → RegisterFailure() 被调用
→ 动态权重关闭，Weight_Current 不变，仍为 5000
→ 下一帧 IsCharged 仍为 true，条件仍满足
→ 触发仍以 5000 权重在池中
→ 再次被选中，再次失败
→ 死循环，AI 愣神整局
```

关键点：AI 触发执行的是**创建队伍并执行脚本**，超武的实际发射是脚本里的一个动作。队伍创建失败时，脚本根本没有执行到发射步骤，`IsCharged` 永远不会变为 `false`。

---

### `6` ChronoCharged（时间球充能完毕）⚠️

- **判断函数**：`ChronoSphereCharged()` @ `0x41F180`
- **判断逻辑**：遍历 `CallingHouse->Supers`，找时间球类型，检查 `IsCharged == true`
- **退出条件**：与铁幕完全相同，只有时间球被实际发射后才退出
- **关闭动态权重的风险**：**极高**，与铁幕完全相同的死锁机制

---

### `7` NeutralOwns（中立方拥有某单位/建筑）

- **判断函数**：`CivilianHouseOwns()` @ `0x41EC90`
- **判断逻辑**：检查中立势力（平民）拥有 `ConditionObject` 类型的数量
- **退出条件**：中立单位被摧毁、被占领后，数量不满足，自然退出
- **关闭动态权重的风险**：低。中立单位会被摧毁，条件自然失效

---

## 五、风险汇总

| 条件类型 | 条件会自然消失 | 触发失败后条件仍满足 | 关闭动态权重风险 |
|---|---|---|---|
| `-1` Pool | ❌ 永远满足 | ✅ 无所谓，随时能成功 | **低** |
| `0` AIOwns | ✅ 单位被摧毁后消失 | ✅ 通常能成功 | **低~中** |
| `1` EnemyOwns | ✅ 敌人单位被摧毁后消失 | ✅ 通常能成功 | **低~中** |
| `2` EnemyYellowPower | ✅ 玩家修电厂后消失 | ❌ 失败不改变玩家电力 | **中** |
| `3` EnemyRedPower | ✅ 玩家修电厂后消失 | ❌ 失败不改变玩家电力 | **中** |
| `4` EnemyCashExceeds | ✅ 玩家花钱后消失 | ❌ 失败不改变玩家金钱 | **中** |
| `5` IronCharged | ❌ 只有发射后才消失 | ❌ **失败不改变充能状态** | **极高** ⚠️ |
| `6` ChronoCharged | ❌ 只有发射后才消失 | ❌ **失败不改变充能状态** | **极高** ⚠️ |
| `7` NeutralOwns | ✅ 中立单位被摧毁后消失 | ✅ 通常能成功 | **低** |

---

## 六、核心结论

**超武触发（`IronCharged` / `ChronoCharged`）是唯一会造成真正死锁的条件类型**，原因在于它们同时满足两个条件：

1. **条件不会自然消失**：超武充能完毕的状态，只有超武被实际发射才能解除，而 AI 触发失败（队伍创建失败）根本不会触发发射逻辑
2. **权重极高**：超武触发的 `Weight_Current` 通常配置为 5000，而普通触发只有 20~500，超武触发被选中的概率高达 91%+

**动态权重是解决此死锁的唯一逃生阀**：触发失败后 `Weight_Current` 逐步降至 `Weight_Minimum`（通常为 0），使其实际上退出竞争，其他触发重新获得机会。关闭动态权重，等于关闭了这个逃生阀。

**其他条件类型（电力、金钱、单位数量）**依赖的状态会随游戏自然波动，即使触发偶尔失败，状态本身也在变化，不会形成永久死锁。
