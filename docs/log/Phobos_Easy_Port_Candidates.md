# 玩家可明显感知的 Phobos 移植候选

## 重新筛选的标准

上一版候选虽然代码短，但递归击杀归属、TileSet 255 断桥和箱子规则都不够直观，不适合作为 `small_Ares` 的首批展示功能。本版改用以下标准：

1. 玩家在普通遭遇战中能立刻看到、听到或通过操作验证；
2. 不先移植 Phobos 的完整对象扩展容器、存档序列化和大型子系统；
3. 首版允许用编译期常量或全局开关验证 Hook，之后再接轻量 INI；
4. 有明确的 Phobos 源码地址、寄存器和配置键依据。

当前 `small_Ares` 只有最小 Syringe Hook 骨架。因此，下列“容易”是指功能主体短，而不是可以跳过 EXE 版本、原始机器码和对象布局校验。

## 第一梯队：明显且适合优先展示

### 1. 载具/建筑出售时在原地显示 `+$金额`

- **玩家效果：** 出售车辆或建筑时，物体上方立即飘出绿色收入数字；这是最直观的 UI 反馈之一。
- **Phobos 证据：**
  - 车辆出售入口：`Phobos/src/Ext/Building/Hooks.Selling.cpp`，Hook `0x4D9F7B`，第 11-24 行计算退款、入账并调用 `FlyingStrings::AddMoneyString`。
  - 矿车卸矿的同类浮字流程：`Phobos/src/Ext/Building/Hooks.Refinery.cpp`，Hook `0x73E3DB` 与 `0x73E4D0`。
- **原配置：** `[AudioVisual] DisplayIncome=`，另有 `DisplayIncome.Houses`、`DisplayIncome.Delay`；建筑类型还可覆盖 `DisplayIncome` 与偏移。
- **建议首版：** 先只做车辆出售浮字，金额直接取 `FootClass::GetRefund()`，全局启用；复用或最小重写游戏已有 Flying String 绘制入口。确认绘制调用后再扩展至建筑和矿场。
- **明显程度：** 极高。
- **预计难度：** 中。主要工作不是退款逻辑，而是定位可复用的浮字绘制函数、颜色和生命周期。
- **依赖：** `FootClass`、`HouseClass`、坐标字段和浮字绘制调用；首版无需对象扩展数据。

### 2. 矿车采矿、卸矿速度与每次卸载量可调

- **玩家效果：** 可做出“高速采矿车”“慢速重型矿车”或瞬间卸矿，经济节奏变化非常明显。
- **Phobos 证据：** `Phobos/src/Ext/Unit/Hooks.Harvester.cpp`：
  - `HarvesterLoadRate`：Hook `0x73D515`、`0x73D5D5`；
  - `HarvesterDumpRate`：Hook `0x73E361`；
  - `HarvesterDumpAmount`：Hook `0x73E411`。
- **原配置键：** 单位类型上的 `HarvesterLoadRate`、`HarvesterDumpRate`、`HarvesterDumpAmount`，读取见 `Phobos/src/Ext/UnitType/Body.cpp` 第 37-39 行。
- **建议首版：** 先使用三个全局编译期常量，完整验证三个 Hook；第二版使用轻量 INI 按 UnitType ID 查值，不需要把数据附着到每个单位实例。
- **明显程度：** 极高。
- **预计难度：** 低到中。三个 Hook 都只替换当前计算值，不创建额外状态。
- **依赖：** `UnitClass::Type` 和类型 ID 的正确偏移；`HarvesterDumpRate` 涉及 x87 浮点栈，必须按原 Hook 约定实现。

### 3. 舰船沉没速度可调

- **玩家效果：** 被击毁舰船可以快速扎入水下，也可以缓慢沉没形成明显的死亡演出。
- **Phobos 证据：** `Phobos/src/Ext/Unit/Hooks.Sinking.cpp`，单 Hook `0x7364DC`；第 5-10 行直接调整当前 Z 坐标变化量。
- **原配置键：** `[UnitType] SinkSpeed=`；读取见 `Phobos/src/Ext/UnitType/Body.cpp` 第 29 行。Phobos 还提供 `Sinkable` 与 `Sinkable.SquidGrab`，但不是首版必需。
- **建议首版：** 仅移植 `SinkSpeed`，用全局常量替代 Phobos 的类型级回退；不要同时移植可沉没判定和乌贼逻辑。
- **明显程度：** 高。
- **预计难度：** 低。功能主体只有一次整数修正。
- **依赖：** Hook 处 `ESI`/`EDX` 语义和原始指令校验；无对象实例状态。

### 4. 飞行单位坠毁旋转强度可调

- **玩家效果：** 飞机或 Jumpjet 坠毁时可剧烈打转、轻微摇摆，或完全不旋转，视觉差异明显。
- **Phobos 证据：** `Phobos/src/Ext/Techno/Hooks.Misc.cpp`，Hook `0x4DECBB`；第 957-977 行以 `CrashSpin.Multiplier` 缩放 `RockingSidewaysPerFrame` 和 `RockingForwardsPerFrame`。
- **原配置键：** `[TechnoType] CrashSpin.Multiplier=`。
- **建议首版：** 使用全局浮点常量；在确认随机数发生器调用前，也可采用固定但带正负交替的摇摆值完成最小验证。第二版再按类型读取。
- **明显程度：** 高。
- **预计难度：** 低到中。
- **依赖：** 两个 Rocking 字段偏移、场景随机数调用约定；无需存档字段。

### 5. 单选单位执行部署命令时播放部署语音

- **玩家效果：** 选中一个可部署单位按部署键时立刻播放其 `VoiceDeploy`，例如基地车和部署型载具有明确语音反馈。
- **Phobos 证据：** `Phobos/src/Ext/Techno/Hooks.Misc.cpp`，Hook `0x730D1F`；第 943-954 行在选中对象数为 1 时调用 `TechnoClass::VoiceDeploy()`。
- **配置：** 使用游戏原生 `VoiceDeploy`，不需要 Phobos 新 INI 键。
- **建议首版：** 原样移植单 Hook。它比“修复热键”更容易被玩家感知，也是验证成员函数调用地址和 `thiscall` 约定的合适小功能。
- **明显程度：** 高，且可重复操作测试。
- **预计难度：** 低。
- **依赖：** `TechnoClass::VoiceDeploy` 函数地址和栈上的 selectedObjectCount 位置必须与目标 EXE 一致。

### 6. 开顶运输载具移动中允许乘员持续开火

- **玩家效果：** 战斗要塞等 OpenTopped 运输单位边移动边由乘员攻击，玩法和观感都非常明显。
- **Phobos 证据：** `Phobos/src/Ext/Techno/Hooks.Transport.cpp`，Hook `0x4D9510`；第 893-952 行处理 `OpenTopped.FireWhileMoving` 与 `OpenTransport.FireWhileMoving`。
- **原配置键：** 全局/运输类型 `OpenTopped.FireWhileMoving=`，乘员类型 `OpenTransport.FireWhileMoving=`。
- **建议首版：** 仅做全局开关，并先支持普通武器乘员；Phobos 同时处理 Locomotor 和 Temporal 武器，这两条特殊分支可在基础功能稳定后补齐。
- **明显程度：** 极高。
- **预计难度：** 中到高。效果值得做，但需要遍历乘员链并正确处理移动开始时游戏对乘员武器状态的重置。
- **依赖：** `UnitClass::Passengers`、`NextObject`、武器选择以及 Locomotor/Temporal 状态布局。应排在前五项之后。

## 第二梯队：同样明显，但基础设施成本更高

| 功能 | 可见效果 | Phobos 证据 / 配置 | 暂不放入首批的原因 |
| --- | --- | --- | --- |
| 矿场/奴隶矿场累计收入浮字 | 每次卸矿显示真实入账金额 | `Hooks.Refinery.cpp` 的 `0x73E3DB`、`0x73E4D0`、`0x522D50`、`0x522E4F`；`DisplayIncome` | 需要跨 Hook 保存余额，并覆盖普通矿车、混合矿种和奴隶矿场；若按建筑累计还需实例状态。 |
| 部署和反部署动画 | 车辆部署时播放专用动画，可反向播放 | `DeployingAnims`、`DeployingAnim.KeepUnitVisible`、`DeployingAnim.ReverseForUndeploy`、`DeployingAnim.UseUnitDrawer` | 视觉效果极好，但 `Hooks.SimpleDeployer.cpp` 关联绘制、任务、方向和动画生命周期，已不是短 Hook。 |
| 碾压时车体倾斜和速度变化 | 坦克压过单位/覆盖物时车身前倾、减速或跳动 | `Hooks.Crushing.cpp`；`TiltsWhenCrushes.*`、`CrushForwardTiltPerFrame`、`CrushSlowdownMultiplier` | 多个 Hook、定时器和实例状态相互配合；应在有最小类型配置与实例 sidecar 后实现。 |
| 按类型自定义出售音效和 EVA | 不同单位/建筑出售时播放不同音效或播报 | `Hooks.Selling.cpp` 的 `0x4D9F7B`、`0x449CC1`、`0x44A7CF`；`SellSound`、`EVA.Sold` | 需要按 TechnoType 查配置，并要兼容建筑 `UndeploysInto` 分支；可在“出售浮字”之后顺势实现。 |
| 乘员随运输载具切换阵营 | 运输载具被控制/换主时内部乘员一并换色、换阵营，离开后可恢复 | `Hooks.Transport.cpp` 的 `0x701881`、`0x71067B`、`0x4DE722`；`Passengers.SyncOwner*` | “离开后恢复”必须为每个乘员保存原所属方，涉及实例扩展和存档；不恢复的简化版仍要仔细处理威胁评估。 |

## 不再作为展示候选

以下功能仍有价值，但不符合“效果明显”的新目标，移到后续修复清单：递归击杀乘员归属、TileSet 255 断桥、建筑放置热键、箱子单位上限、免费 MCV 资金门槛、箱子仅陆地。它们不应占用首批六个展示位。

## 推荐实施顺序

1. **部署语音**：单 Hook、无需新配置，最快获得可重复的视听结果。
2. **舰船沉没速度**：单 Hook、全局常量即可形成显著差异。
3. **矿车采集/卸载参数**：三个短 Hook，可直接改变经济节奏。
4. **坠毁旋转倍率**：验证浮点字段与随机数调用。
5. **出售收入浮字**：补足最小绘制能力后，形成最显眼的 UI 功能。
6. **开顶运输移动射击**：作为首轮中最有玩法价值、也最复杂的一项。

类型级配置不必一开始就复制 Phobos ExtContainer。可以先建立一个不参与存档的只读配置表，以原生 TechnoType 指针或 ID 为键，在规则载入后读取一次；上述功能都不需要为每个地图对象序列化新增字段。

## 必须遵守的版本限制

上述地址来自 Phobos 面向 Yuri's Revenge 1.001 的实现。目标 `gamemd.exe` 可能经过修改，因此每个 Hook 落地前必须：

1. 确认 PE 时间戳、文件哈希和映像基址；
2. 读取 Hook 地址附近至少 16 字节并反汇编；
3. 校验被覆盖完整指令、寄存器语义和跳回地址；
4. 不匹配时拒绝安装该功能，而不是按 Phobos 地址盲写；
5. 对 `Type`、`Passengers`、`Location`、Rocking 字段等对象偏移单独验证。