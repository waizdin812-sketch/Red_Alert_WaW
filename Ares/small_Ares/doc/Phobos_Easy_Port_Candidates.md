# 可优先移植的 Phobos 功能

本文只列出已在 Phobos 源码中确认、且适合当前 `small_Ares` 最小 Syringe 工程快速实现的功能。这里的“快速”指不先建立 Phobos 式对象扩展容器、INI 扩展读取、存档序列化和 YRpp 完整类型包装。

当前工程证据：`small_Ares.cpp` 仅使用 `Syringe.h` 的 `DECLARE_HOOK` / `SYRINGE_HOOK`，现阶段没有规则扩展或对象扩展框架。因此，以下候选优先是固定补丁和只依赖已有游戏对象字段的短 Hook。

## 第一批：建议直接实现

### 1. 修复递归杀死乘员时的归属错误

- 效果：运输载具死亡并递归杀死乘员时，击杀归属由运输载具修正为正确的单位。
- Phobos 证据：`Phobos/src/Misc/Hooks.BugFixes.cpp` 第 29-32 行，单字节补丁 `DEFINE_PATCH(0x707CF2, 0x55)`。
- 移植方式：在 DLL 初始化时验证原始机器码后写入一个字节，或用等效的小型 patch 注册机制。
- 配置：无。
- 预计难度：低。
- 主要依赖：目标 `gamemd.exe` 必须与 Phobos 使用的 YR 1.001 地址一致；需要给 `small_Ares` 增加安全写内存和原始字节校验。

### 2. 修复 TileSet 大于等于 255 时东北-西南断桥无法修复

- 效果：地图剧院 INI 使用编号大于等于 255 的 TileSet 时，避免一个未使用数组溢出覆盖桥梁变量，令东北-西南方向断桥可以正常维修。
- Phobos 证据：`Phobos/src/Misc/Hooks.BugFixes.cpp` 第 15-27 行，两处跳转补丁：`0x545CE2 -> 0x545CE9`、`0x546C23 -> 0x546C8B`。
- 移植方式：实现通用 5 字节相对跳转写入，然后注册两条跳转。
- 配置：无。
- 预计难度：低。
- 主要依赖：同上，只依赖确定的可执行文件版本和补丁前机器码校验。

### 3. 修复建筑放置热键不响应

- 效果：修复建筑放置热键失效问题，并在对象放置后清理侧边栏标签对象。
- Phobos 证据：`Phobos/src/Misc/Hooks.BugFixes.cpp` 第 239-249 行：一处跳转补丁 `0x4ABBD5 -> 0x4ABBDC`，一处 `HouseClass::PlaceObject` Hook（地址 `0x4FB2DE`）。
- 移植方式：先实现前半部分跳转补丁；后半部分需确认 `TechnoClass::ClearSidebarTabObject` 的调用地址或补齐最小 YRpp 声明后再加 Hook。
- 配置：无。
- 预计难度：低到中。
- 主要依赖：前半部分仅依赖版本校验；完整修复额外依赖游戏成员函数调用约定确认。

### 4. 箱子奖励单位数量上限

- 效果：限制每个玩家可从箱子获得单位的最大数量，达到上限后不再给予单位箱子奖励。
- Phobos 证据：`Phobos/src/Misc/Hooks.Crates.cpp` 第 63-73 行，单 Hook `0x481C27`；判断对象为 `HouseClass*`，只读取 `OwnedUnits`。
- 原配置键：`[General] UnitCrateVehicleCap=`，Phobos 默认值为 `50`，负数表示不限制。定义及默认值见 `Phobos/src/Ext/Rules/Body.h` 第 204-206、704-706 行。
- 快速首版：先用 `constexpr int` 固定上限，或用一个简单 INI 整数读取替代 `RulesExt`。
- 预计难度：低到中。
- 主要依赖：需确认当前 `gamemd.exe` 中 `HouseClass::OwnedUnits` 偏移；不需要单位类型扩展、对象附加数据或存档字段。

### 5. 免费基地车箱子的资金门槛

- 效果：玩家没有建筑且没有基地车时，只有可用资金超过指定门槛才强制获得基地车箱子。
- Phobos 证据：`Phobos/src/Misc/Hooks.Crates.cpp` 第 41-61 行；Hook 地址 `0x481BB8`，读取原生 `RulesClass::FreeMCV`、玩家资金、基地模式、拥有建筑数和拥有基地车数。
- 原配置键：`[General] FreeMCV.CreditsThreshold=`，Phobos 默认 `1500`。定义及默认值见 `Phobos/src/Ext/Rules/Body.h` 第 206、706 行。
- 快速首版：以固定阈值实现；随后再接入简单 INI 整数读取。
- 预计难度：中。
- 主要依赖：需要最小化的 `HouseClass`、`RulesClass` 和会话配置字段偏移确认；不需要 Phobos 对象扩展容器。

### 6. 禁止箱子生成在水面

- 效果：随机箱子的候选格位于水面时，不在该位置生成箱子。
- Phobos 证据：`Phobos/src/Misc/Hooks.Crates.cpp` 第 3-39 行，Hook 地址 `0x56BD8B`，开关判断位于第 22-25 行。
- 原配置键：`[General] CrateOnlyOnLand=`，Phobos 默认 `false`。定义及默认值见 `Phobos/src/Ext/Rules/Body.h` 第 204、704 行。
- 预计难度：中。
- 主要依赖：需最小化声明或确认 `MapClass` / `CellClass` / `LandType` / `NearByLocation` 调用，不需要每单位扩展数据。
- 备注：代码量不长，但涉及地图坐标与路径格搜索；应排在前五项之后。

## 第二批：源码短，但不应作为当前第一轮目标

以下功能都已在 Phobos 中实现，但每项需要 `UnitTypeExt`、`RulesExt`、计时器、类型 INI 读取或多个关联 Hook。除非先为 `small_Ares` 建好该基础设施，否则不能诚实地称为“马上可实现”。

| 功能 | Phobos 配置 / 证据 | 暂缓原因 |
| --- | --- | --- |
| 碾压减速、跳动与跳动幅度 | `CrushSlowdownMultiplier`、`SkipCrushSlowdown` 等；`Phobos/src/Ext/Unit/Hooks.Crushing.cpp` 第 40-109 行 | 同时依赖单位类型扩展与全局规则扩展，且覆盖履带和舰船多个 Hook。 |
| 单位沉没速度与可沉没开关 | `SinkSpeed`、`Sinkable`、`Sinkable.SquidGrab`；`Phobos/src/Ext/Unit/Hooks.Sinking.cpp` | 需要单位类型和全局规则的级联回退。 |
| 部署开火的 FireOnce 冷却 | `DeployFire` / 武器 `FireOnce`；`Phobos/src/Ext/Unit/Hooks.DeployFire.cpp` 第 3-67 行 | 需要单位实例扩展中的 `DeployFireTimer`，还依赖武器获取和任务控制逻辑。 |
| 矿车采集/卸载速率 | `HarvesterLoadRate`、`HarvesterDumpRate`；`Phobos/src/Ext/Unit/Hooks.Harvester.cpp` | 多处采集与卸载 Hook，且是按单位类型读取扩展 INI。 |
| 矿场收入显示和累计 | `DisplayIncome`、`Refinery.UseNormalActiveAnim`；`Phobos/src/Ext/Building/Hooks.Refinery.cpp` | 需要建筑实例扩展、浮动文字系统与建筑类型扩展。 |

## 实施顺序

1. 先在 `small_Ares` 增加经过原始字节校验的补丁写入助手，并实现“递归乘员归属”和“TileSet 255 断桥”两个纯补丁。
2. 增加单 Hook 的箱子单位数量上限，先以编译期常量验证行为，再决定是否加入轻量 INI 读取。
3. 实现免费基地车资金门槛。
4. 最后评估是否补足地图类声明后实现“箱子仅陆地”。

## 版本限制

以上地址来自 Phobos 针对 Yuri's Revenge 1.001 的实现。`small_Ares` 当前握手也限制了 YR 1.001 时间戳，但其源码说明目标 EXE 是修改/扩展版本。因此每个补丁或 Hook 落地前都必须读取并比对目标地址处的原始字节；不匹配时必须拒绝安装该功能，不能盲写。