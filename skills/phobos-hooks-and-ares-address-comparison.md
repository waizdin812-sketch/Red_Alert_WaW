# Phobos Hook、基址与 Ares 地址体系对照

## 1. 调查范围

- Phobos 仓库：`D:\wenjian\moxing\qt5\Red_Alert_WaW\Phobos\Phobos`
- 分支：`develop`
- 提交：`209d096c99b52a7618bc26d8d98332499004c81e`
- 主要代码：`src`、`YRpp`
- 构建目标：32 位 Windows DLL，配置见 `Phobos.props` 的 `DynamicLibrary` 和 `Win32`
- 注入器：当前代码要求 SyringeEx；`Phobos::ExeRun()` 会检查 ESP 修改、ZF 保存和相对地址修复能力
- 统计口径：扫描 `src` 下 C++ 文件中的 `DEFINE_HOOK` 和 `DEFINE_HOOK_AGAIN`

本次静态扫描得到 1,640 条 Hook 声明。它们不是 1,640 个互不相关的游戏功能：一个功能通常需要分别 Hook 构造、析构、AI、绘制、伤害、存档和读档等路径。

## 2. 结论：与 Ares 使用的是不是同一套基址

### 2.1 简短答案

**对 `gamemd.exe` 而言，基本是同一套地址空间；对各自 DLL 而言，不是同一个基址。**

Phobos 和 Ares 都面向《尤里的复仇》1.001 的 `gamemd.exe`，YRpp 类定义和 Hook 宏中的地址通常是游戏进程中的绝对虚拟地址（VA）。例如：

- Phobos 在 `src/Phobos.cpp` 中直接补丁 `0x00474200`、`0x00474314`、`0x00528A10` 等地址。
- Phobos Hook 地址范围从约 `0x004103D0` 到 `0x007CD810`，都落在原版 `gamemd.exe` 的典型映像地址范围内。
- 当前资金实验使用的 `0x0055AFB3` 也是同一种 `gamemd.exe` VA 表达，不是 DLL 内偏移。
- Ares 和 Phobos 同时运行时会改写同一份 `gamemd.exe` 代码，因此 Hook 地址完全相同或区间重叠时必须检查冲突或堆叠顺序。

### 2.2 三种“基址”不能混为一谈

| 概念 | 含义 | Phobos/Ares 关系 |
|---|---|---|
| `gamemd.exe` ImageBase | 原版 EXE 的首选装载基址，通常为 `0x00400000` | 两者面向同一个 EXE，因此相同 |
| Hook 地址 | `DEFINE_HOOK(0x..., ...)` 中的游戏代码 VA | 使用同一套 YR 1.001 地址地图，通常可直接对照 |
| DLL 模块基址 | Windows 给 `Phobos.dll`、`Ares.dll` 分配的实际装载地址 | 各自独立，运行时可能变化，绝不能互换 |

若把 EXE VA 换成 RVA，公式是：

```text
RVA = VA - 0x00400000
```

例如 `0x0055AFB3` 对应 RVA `0x0015AFB3`。PE 文件偏移还要继续按所在节的 `VirtualAddress` 和 `PointerToRawData` 换算，不能直接拿 RVA 当文件偏移。

### 2.3 “差不多”不等于可盲用

地址相同只说明目标是同一版游戏代码，不能说明 Hook 一定兼容：

1. Ares 可能先改写目标指令，Phobos 再由 SyringeEx 安装 Hook。
2. 两者可在同一地址建立 stacked hook，但只有各 Hook 按约定返回 `0` 或正确目标时才安全。
3. Hook 覆盖长度可能不同，起始地址不同也可能发生区间重叠。
4. 某 Hook 的返回地址可能落入另一个 Hook 覆盖区。
5. Phobos 仓库内置 `.agents/skills/check-hooks/ares_3.0p1_hooks.cpp` 和冲突检查脚本，说明项目本身也把 Ares Hook 冲突视为必须检查的问题。
6. Phobos 的 `AresHelper` 会分别记录 `AresBaseAddress` 和 `PhobosBaseAddress`，并根据 Ares DLL 时间戳识别 Ares 3.0/3.0p；这是 DLL 间互操作，不代表两 DLL 基址相同。

因此，把新的裸 EXE 补丁放到 Phobos/Ares 环境前，应至少检查 `[地址, 地址 + 覆盖长度)` 是否与两者冲突。`0x0055AFB3` 在本次 Phobos 1,640 条宏解析中未发现同起点 Hook，但仍应检查静态补丁、覆盖区间和 Ares Hook，而不能只查同名地址。

## 3. Phobos 的 Hook 实现方式

Phobos 不只使用一种 Hook：

- `DEFINE_HOOK`：在指定 `gamemd.exe` 地址安装 Syringe/SyringeEx Hook。
- `DEFINE_HOOK_AGAIN`：让同一处理函数复用于另一个入口。
- `DEFINE_JUMP`：写入静态跳转，当前源码约有 87 处文本引用。
- `DEFINE_PATCH`：声明静态字节补丁，当前源码约有 45 处文本引用。
- `Patch::Apply_RAW`：运行时写入原始字节，约 46 处文本引用。
- `Patch::Apply_CALL`：改写 CALL 目标，约 54 处文本引用。
- VTable/offset patch：替换虚函数或函数指针。

`Patch::ApplyStatic()` 在 `Phobos::ExeRun()` 中统一应用静态补丁。Phobos 由 DLL 承载 C++ 状态、扩展对象和存档数据，不像 `gamemd_initmoney.exe` 那样是完全自包含的 EXE code cave。

## 4. Hook 分布

按源码子系统统计的主要 Hook 声明数如下。数量用于衡量介入范围，不等于用户可见功能数。

| 子系统 | Hook 数 | 主要职责 |
|---|---:|---|
| `Ext/Techno` | 384 | 所有可作战对象的公共行为、武器、伤害、运输、绘制 |
| `Misc` | 353 | 原版修复、UI、兼容、性能、日志和全局规则 |
| `Ext/Building` | 105 | 建筑生产、出售、维修、驻军、工厂、精炼厂 |
| `Ext/Unit` | 97 | 车辆部署、碾压、采矿、跳跃飞行、下沉和卸载 |
| `Ext/Aircraft` | 72 | 飞机任务、机场、弹药、坠毁、绘制和目标选择 |
| `Ext/House` | 58 | 阵营、AI、资金/电力、生产和外交 |
| `Ext/Bullet` | 47 | 抛射体、爆炸、障碍、弹道和目标坐标 |
| `Ext/BuildingType` | 43 | 建筑类型、升级、放置和建造限制 |
| `Ext/Scenario` | 43 | 场景状态、变量、路径点、存读档 |
| `Ext/WarheadType` | 42 | 弹头伤害、效果、目标过滤和引爆逻辑 |
| `Ext/Anim` | 40 | 动画伤害、生成单位、所有权、绘制和生命周期 |
| `Ext/TechnoType` | 34 | 单位类型、多武器、传送、矩阵和通用类型属性 |
| `Ext/TerrainType` | 26 | 地形对象、可通行性、伤害和资源生成 |
| `Ext/Infantry` | 22 | 步兵开火、死亡、部署和特殊行为 |
| `Ext/RadSite` | 20 | 辐射场创建、衰减、伤害和绘制 |
| `Ext/Rules` | 20 | 全局 INI 规则、图像和类型注册 |
| `Ext/SWType` | 18 | 超级武器发射、目标、AI 和界面 |
| `Ext/Sidebar` | 15 | 侧边栏、标签页、超级武器栏和按钮 |
| `Ext/EBolt` | 15 | 电弧武器绘制、颜色、宽度和生命周期 |
| `Ext/Side` | 11 | 阵营 UI、侧边栏布局和默认资源 |
| `Ext/Cell` | 10 | 单元格占用、桥梁、资源和绘制辅助 |

此外还有 Team、Script、TAction、TEvent、Trigger、Tiberium、Overlay、VoxelAnim、Particle、CaptureManager、Beacon、Blowfish 等较小子系统。

## 5. 功能清单

以下按“玩家或 Mod 作者能使用/感知的能力”归类。括号中给出主要源码位置。

### 5.1 扩展对象与基础设施

- **扩展数据容器**：为 Aircraft、Building、Bullet、House、Techno、Warhead、Weapon 等原版对象附加 Phobos 数据，并处理构造/析构。（`src/Phobos.Ext.cpp`、`src/Ext/*/Body.cpp`）
- **存档/读档扩展**：序列化扩展对象、全局状态、变量、新类型和运行中效果。（`src/Phobos.Save.cpp`、各 `Body.cpp`）
- **INI 读取扩展**：规则继承、include、扩展标签解析、类型注册和默认值处理。（`src/Phobos.INI.cpp`、`src/Misc/Hooks.INIInheritance.cpp`）
- **Ares 互操作**：识别 Ares 版本、兼容或接管特定 Ares 行为，并避免已知冲突。（`src/Misc/Hooks.Ares.cpp`、`src/Utilities/AresHelper.*`）
- **命令行和启动流程**：图标、INI inheritance/include、异常处理器和开发版提示。（`src/Phobos.cpp`）

### 5.2 附加效果、护盾和状态系统

- **Attach Effect**：给单位附加持续效果，支持持续时间、叠加、刷新、移除及来源/目标关联。（`src/New/Entity/AttachEffectClass.*`）
- **护盾系统**：独立护盾生命值、恢复、破盾、护盾动画、伤害吸收和护盾类型。（`src/New/Entity/ShieldClass.*`）
- **类型转换**：按规则把对象转换为另一类型，并保留或调整状态。（`src/New/Type/Affiliated/TypeConvertGroup.*`）
- **乘员删除**：按配置周期性删除运输载具中的乘员并产生对应结果。（`PassengerDeletionTypeClass.*`）
- **拦截器**：允许武器/单位拦截来袭抛射体。（`InterceptorTypeClass.*`、Bullet/Techno Hook）
- **自定义辐射类型**：不同辐射颜色、强度、衰减和伤害规则。（`RadTypeClass.*`、`Ext/RadSite`）

### 5.3 武器、开火与目标选择

- **多武器逻辑**：突破原版主副武器限制，按炮塔、目标或条件选择武器。（`Ext/TechnoType/Hooks.MultiWeapon.cpp`）
- **武器射程扩展**：最小/最大射程、单位格判断和目标相关射程。（`Ext/Techno/Hooks.WeaponRange.cpp`）
- **开火限制**：按移动、部署、乘员、地形、目标状态、弹药等条件禁止或允许开火。（`Hooks.Firing.cpp`）
- **目标评估**：扩展 AI 威胁判断、合法目标过滤和自动选敌。（`Hooks.TargetEvaluation.cpp`、`Hooks.Targeting.cpp`）
- **武器视觉效果**：激光、电弧、粒子、动画、炮口和自定义颜色。（`Hooks.WeaponEffects.cpp`、`Misc/Hooks.LaserDraw.cpp`、`Ext/EBolt`）
- **激光尾迹**：单位或抛射体移动时生成可配置尾迹。（`LaserTrailClass.*`）
- **空袭扩展**：设计ator、空袭呼叫、目标状态和空袭相关 AI。（`Ext/Techno/Hooks.Airstrike.cpp`）
- **磁暴/电弧修正**：Bolt 绘制、生命周期、颜色和渲染修复。（`Ext/EBolt`）

### 5.4 弹头、伤害和引爆

- **扩展弹头效果**：在引爆时执行额外伤害、状态、动画、单位操作和范围逻辑。（`Ext/WarheadType/Detonate.cpp`）
- **伤害目标过滤**：按对象类别、所属方、空地状态和类型限制受影响目标。（`Ext/WarheadType/Hooks.cpp`）
- **暴击/条件效果**：按概率或条件触发额外效果。（Warhead/Techno 扩展）
- **伤害接收管线**：护甲、护盾、免疫、附加效果、击杀归属和死亡处理。（`Ext/Techno/Hooks.ReceiveDamage.cpp`）
- **建筑与辐射伤害修正**：修复或优化建筑受辐射和范围伤害的处理。（`Misc/Hooks.BugFixes.cpp`、`Ext/RadSite`）
- **动画伤害扩展**：动画伤害、所有者、目标和生成单位逻辑。（`Ext/Anim`）

### 5.5 抛射体与弹道

- **Phobos 自定义弹道**：由 Phobos trajectory 接管抛射体位置和命中计算。（`Ext/Bullet/Trajectories/PhobosTrajectory.cpp`）
- **弹道类型扩展**：直线、弧线、追踪或其他轨迹参数及序列化。（`Ext/Bullet/Trajectories`）
- **中途引爆和命中逻辑**：按距离、目标丢失、障碍物或条件提前引爆。（`Hooks.DetonateLogics.cpp`）
- **障碍物判定**：墙、悬崖、建筑、地形和桥梁对抛射体的影响。（`Hooks.Obstacles.cpp`）
- **抛射体所有权与目标坐标**：修正 firer、owner、target、爆炸位置及击杀归属。（`Ext/Bullet/Hooks.cpp`）
- **抛射体拦截**：检测拦截武器、可拦截状态和销毁结果。（Bullet/Interceptor Hook）

### 5.6 单位通用行为

- **初始强度和生命状态**：对象初始化时应用扩展生命/状态规则。（`Ext/Techno/Hooks.cpp`）
- **隐形与反隐形**：隐形状态、显形条件、传感器和绘制。（`Hooks.Cloak.cpp`）
- **颜色和色调**：受效果、电力、所属方和状态影响的单位 tint。（`Hooks.Tint.cpp`）
- **状态条与图标**：生命、弹药、乘员、护盾、附加效果等 pip。（`Hooks.Pips.cpp`）
- **选择框与徽章**：自定义选择框、军衔/身份徽章和对象信息。（`SelectBoxTypeClass.*`、`InsigniaTypeClass.*`）
- **传送扩展**：Chrono/teleport 的目标、延迟、动画和状态处理。（`Ext/TechnoType/Hooks.Teleport.cpp`）
- **矩阵与绘制变换**：Voxel/SHP 朝向、倾斜、炮塔和变换矩阵。（`Hooks.MatrixOp.cpp`）
- **移动限制**：按部署、脚本、状态或配置阻止车辆移动。（`Ext/Unit/Hooks.DisallowMoving.cpp`）

### 5.7 运输、乘员和载具

- **运输载具扩展**：装载、卸载、乘员顺序、开火口和载具状态。（`Ext/Techno/Hooks.Transport.cpp`）
- **载员开火**：乘员或 open-topped 单位的目标、武器和伤害归属。（Techno/Infantry Hook）
- **自动或条件卸载**：在任务、地点、部署或载具状态下卸载。（`Ext/Unit/Hooks.Unload.cpp`）
- **乘员删除与副作用**：定时移除、伤害、资源或动画结果。（`PassengerDeletionTypeClass.*`）
- **单位生成**：动画、武器或触发器生成指定类型单位。（`CreateUnitTypeClass.*`、`AnimCreateUnit.cpp`）

### 5.8 车辆、采矿、部署和碾压

- **采矿车逻辑**：采集、返厂、资源选择、AI 和卸矿。（`Ext/Unit/Hooks.Harvester.cpp`）
- **资源吞噬**：对象按规则消耗矿石/宝石并产生效果。（`TiberiumEaterTypeClass.*`）
- **简单部署**：车辆原地展开/收起和对应动画、任务状态。（`Hooks.SimpleDeployer.cpp`）
- **部署变建筑**：`DeploysInto` 的放置、所有权、朝向和状态转移。（`Hooks.DeploysInto.cpp`）
- **部署开火**：部署动作与武器开火联动。（`Hooks.DeployFire.cpp`）
- **碾压扩展**：可碾压对象、伤害、动画和双方条件。（`Hooks.Crushing.cpp`）
- **跳跃飞行载具**：Jumpjet 高度、移动、停靠和任务修正。（`Hooks.Jumpjet.cpp`）
- **下沉与水面行为**：海军单位下沉、销毁和绘制。（`Hooks.Sinking.cpp`）

### 5.9 飞机

- **机场与停机位**：机场关联、停靠、起降和无机场行为。（`Ext/Aircraft/Hooks.cpp`）
- **弹药与攻击轮次**：飞机攻击、返航、重装和目标保持。（同上）
- **运输机/货运机**：Cargo Plane 入场、卸载和路线。（Aircraft Hook）
- **飞机坠毁与死亡**：失控、坠毁动画、伤害和残骸。（Aircraft/Techno Hook）
- **飞机绘制**：SHP/Voxel、影子、炮塔和额外图层。（Aircraft/Matrix Hook）
- **飞机追踪器修复**：修正原版 aircraft tracker 数据。（`Misc/Hooks.BugFixes.cpp`）

### 5.10 建筑、生产和基地

- **生产队列和工厂**：单位生产、出厂、集结点和工厂选择。（`Ext/Building/Hooks.Production.cpp`）
- **单位出厂**：陆军、海军、飞机从不同工厂/出口生成。（`Hooks.UnitFromFactory.cpp`）
- **海军 AI 生产**：AI 海军工厂和海军单位生产决策。（`Ext/House/Hooks.AINavalProduction.cpp`）
- **建筑放置**：地形、占地、邻接、建造范围和预览。（`Ext/BuildingType/Hooks.Placing.cpp`）
- **建筑升级**：升级合法性、槽位、绘制和状态。（`Hooks.Upgrade.cpp`）
- **出售逻辑**：出售所得、乘员、动画和特殊建筑处理。（`Ext/Building/Hooks.Selling.cpp`）
- **维修与磨碎**：维修规则、grinder 接收目标、退款和结果。（`Hooks.Grinding.cpp`）
- **精炼厂与卸矿**：矿车入厂、资源结算、出口和多精炼厂行为。（`Hooks.Refinery.cpp`）
- **建筑卸载**：驻军/乘员/单位从建筑释放。（`Hooks.Unload.cpp`）
- **电力和在线状态**：低电力、EMP、停电对建筑功能和绘制的影响。（Building/House/Techno Hook）

### 5.11 阵营、玩家和 AI

- **House 扩展状态**：阵营级变量、对象统计、生产和存档。（`Ext/House`）
- **AI 生产**：陆军、海军、飞机及工厂选择修正。（House/Building Hook）
- **强制敌对关系**：按配置改变敌我判断。（`Hooks.ForceEnemy.cpp`）
- **占领与心灵控制**：CaptureManager 容量、控制者、释放和目标合法性。（`Ext/CaptureManager`）
- **雷达干扰**：Ares 兼容的 RadarJammer 实体与状态。（`New/Entity/Ares/RadarJammerClass.*`）
- **阵营 UI 资源**：侧边栏位置、图像、颜色、EVA 和默认内容。（`Ext/Side`、`Ext/HouseType`）
- **小队与脚本 AI**：Team/TeamType/Script 的目标、任务、成功失败和执行修正。（`Ext/Team`、`Ext/Script`）

### 5.12 超级武器

- **自定义发射条件**：目标单元格、合法对象、费用、冷却和状态限制。（`Ext/SWType/Hooks.cpp`）
- **AI 超级武器选点**：扩展 AI 的目标评估和发射时机。（SWType/House Hook）
- **超级武器侧边栏**：独立 SW 栏、按钮、状态和输入。（`Ext/Sidebar/SWSidebar`）
- **超级武器效果互操作**：与弹头、动画、单位生成和地图状态联动。（SWType/TAction Hook）

### 5.13 地图、地形和资源

- **可通行地形对象**：特定 TerrainType 可穿过、占格或影响路径。（`Ext/TerrainType/Hooks.Passable.cpp`）
- **地形伤害和销毁**：受击、死亡动画、资源/单位产生。（`Ext/TerrainType/Hooks.cpp`）
- **矿石与宝石扩展**：Tiberium 类型、生长、蔓延、价值和绘制。（`Ext/Tiberium`）
- **Overlay 扩展**：墙、资源及覆盖物的类型和绘制逻辑。（`Ext/OverlayType`、`Misc/Hooks.Overlay.cpp`）
- **Veinhole Monster 修复/扩展**：矿脉怪物的生成、更新和伤害。（`Misc/Hooks.VeinholeMonster.cpp`）
- **Cell 与桥梁修正**：占用、桥面、地面层和路径相关判断。（`Ext/Cell`）

### 5.14 地图脚本、变量和触发器

- **局部/全局变量**：场景变量读写、运算、比较和存档。（`Ext/Scenario/Hooks.Variables.cpp`）
- **扩展 Trigger Event**：新增或修正事件条件。（`Ext/TEvent/Hooks.cpp`）
- **扩展 Trigger Action**：新增动作，如变量、单位、效果或界面操作。（`Ext/TAction/Hooks.cpp`）
- **Trigger 生命周期**：触发、重复、销毁和关联对象处理。（`Ext/Trigger/Hooks.cpp`）
- **路径点扩展**：路径点读取、绘制、编号和脚本访问。（`Ext/Scenario/Hooks.Waypoints.cpp`）
- **脚本动作扩展**：AI 小队脚本的目标和任务处理。（`Ext/Script/Hooks.cpp`）
- **Beacon 行为**：信标对象和相关显示/交互修正。（`Ext/Beacon`）

### 5.15 动画、Voxel 和粒子

- **动画创建单位**：动画结束或特定帧生成单位并设置所有权。（`Hooks.AnimCreateUnit.cpp`）
- **动画所有权与伤害**：来源阵营、击杀归属、伤害和目标。（`Ext/Anim/Hooks.cpp`）
- **Voxel 动画扩展**：生命周期、弹头、伤害、所有者和保存。（`Ext/VoxelAnim`、`Ext/VoxelAnimType`）
- **粒子/粒子系统扩展**：类型读取、更新、绘制和伤害。（`Ext/ParticleType`、`Ext/ParticleSystemType`）
- **Alpha/PCX/光照修复**：透明图像、PCX 资源和光照效果处理。（`Misc/Hooks.AlphaImage.cpp`、`Hooks.PCX.cpp`、`Hooks.LightEffects.cpp`）

### 5.16 UI、信息显示和操作命令

- **伤害数字**：在世界中显示伤害或治疗数值。（`Commands/DamageDisplay.cpp`、`Misc/FlyingStrings.cpp`）
- **数字状态显示**：显示生命、护盾、弹药等数值。（`DigitalDisplayTypeClass.*`）
- **自定义横幅**：在屏幕指定区域显示文本/图像信息。（`BannerClass.*`）
- **工具提示扩展**：侧边栏、单位和规则的增强 tooltip。（`Misc/PhobosToolTip.cpp`）
- **消息列表**：显示、隐藏和管理游戏消息。（`Hooks.MessageList.cpp`、`MessageColumn.cpp`）
- **选择增强**：选择过滤、选中已占领对象、选择框和取消选择命令。（`Misc/Selection.cpp`、`Commands/SelectCaptured.cpp`）
- **侧边栏扩展**：按钮、标签、布局、位置和超级武器栏。（`Ext/Sidebar`）
- **鼠标滚轮滚屏**：窗口消息和输入扩展。（`Commands/Commands.cpp`）
- **输入法/文本输入**：IME composition 和文本编辑修正。（`Misc/TextInput.cpp`）
- **现代窗口样式与图标**：Common Controls v6、应用图标和对话框外观。（`src/Phobos.cpp`、`Misc/Hooks.UI.cpp`）
- **帧步进/逐帧模式**：暂停后逐帧执行，便于测试。（`Commands/FrameByFrame.cpp`、`FrameStep.cpp`）
- **快速保存**：键盘命令触发快速存档。（`Commands/QuickSave.cpp`）
- **下一空闲矿车**：快速定位空闲采矿单位。（`Commands/NextIdleHarvester.cpp`）
- **对象信息**：开发/调试时查看对象运行数据。（`Commands/ObjectInfo.cpp`）
- **切换范围和显示**：设计ator 范围、数字显示、消息、SW 栏等开关命令。（`src/Commands`）

### 5.17 性能、同步、诊断和崩溃处理

- **原版 Bug 修复集合**：该文件单独包含约 207 条解析出的 Hook，覆盖飞机、寻路、绘制、任务、内存和规则错误。（`Misc/Hooks.BugFixes.cpp`）
- **性能优化**：可关闭或优化气球悬停寻路、建筑辐射伤害、激光追踪和同步日志等热点。（`Phobos::Optimizations`、Misc Hook）
- **同步日志**：记录联机不同步相关状态和关键对象。（`Misc/SyncLogging.cpp`）
- **异常处理与转储**：捕获异常、生成 crash dump 和报告。（`Misc/ExceptionHandler.*`）
- **重试/错误对话框**：提供更完整的失败提示和恢复界面。（`Misc/RetryDialog.cpp`）
- **游戏速度/FPS**：速度档、帧率和定时相关修正。（`Misc/Hooks.Gamespeed.cpp`、`Hooks.Timers.cpp`）
- **Blitter 修复**：软件渲染 blit、透明和像素处理修正。（`Misc/BlittersFix.cpp`）
- **Blowfish Hook**：接入游戏使用的 Blowfish 相关路径。（`src/Blowfish/Hooks.Blowfish.cpp`）

## 6. 与 `SmallAres_SetInitialMoney` 的关系

当前资金 Hook 使用 `0x0055AFB3`，本质上与 Phobos 的 `DEFINE_HOOK(地址, 名称, 长度)` 使用同一种游戏 VA。

可选集成方式有三种：

1. **继续用独立 EXE 补丁**：不依赖 DLL，但要确保与 Ares/Phobos 在目标地址的运行时改写不冲突。
2. **做成 Phobos Hook**：在 Phobos 源码中用 `DEFINE_HOOK` 实现，并把每局 armed 状态纳入场景初始化/存档规则；适合已经固定依赖 Phobos 的 Mod。
3. **做成独立 Syringe DLL**：与 Ares/Phobos 并行注入，但必须做 Hook 冲突审计和加载顺序测试。

若同时运行 `gamemd_initmoney.exe` 和 Phobos，SyringeEx 看到的 `0x0055AFB3` 已经是 EXE 补丁写入的 JMP，不再是原版 6 字节。是否能安全挂 Hook 取决于 SyringeEx 安装时的反汇编/跳板行为，因此不应把“Phobos 没有同起点 Hook”当成运行兼容证明。最稳妥的做法是选择一个所有者：要么由 EXE code cave 独占该点，要么把功能迁入 Phobos/Ares Hook。

## 7. 后续定位具体 Hook 的方法

查功能名：

```powershell
Get-ChildItem 'D:\wenjian\moxing\qt5\Red_Alert_WaW\Phobos\Phobos\src' -Recurse -File -Include *.cpp |
    Select-String 'DEFINE_HOOK.*关键词'
```

查具体地址：

```powershell
Get-ChildItem 'D:\wenjian\moxing\qt5\Red_Alert_WaW\Phobos\Phobos\src' -Recurse -File -Include *.cpp,*.h |
    Select-String '55AFB3'
```

检查新 Hook 与 Ares 的冲突时，优先使用仓库自带工具：

```powershell
Set-Location 'D:\wenjian\moxing\qt5\Red_Alert_WaW\Phobos\Phobos'
python .agents\skills\check-hooks\discover_hooks.py --json-only
```

冲突审计还应覆盖：Hook 覆盖长度、静态 `DEFINE_JUMP/DEFINE_PATCH`、`Patch::Apply_*`、返回地址及实际运行时 `HookAnalysis.txt`。

## 8. 调查限制

- 本文是对提交 `209d096...` 的静态源码归类，不是某个正式 release 的标签手册。
- 1,640 是宏声明数；`DEFINE_HOOK_AGAIN`、条件编译和同函数多入口会造成重复语义。
- 部分功能依赖 Ares，部分会在检测到 Ares 后走兼容分支；应以具体 INI 标签和实现代码为准。
- 本次未启动游戏，也未生成 SyringeEx 的运行时 `HookAnalysis.txt`，所以没有证明 `gamemd_initmoney.exe + Ares + Phobos` 的动态兼容性。
- 根目录当前未找到预期的 `gamemd.exe` 文件，本文沿用已经验证过的原始 EXE 哈希和标准 YR 1.001 ImageBase 结论，没有重新读取该文件 PE 头。

## 9. 最终判断

- **地址体系：一样。** Phobos、Ares 和资金 Hook 都把 `gamemd.exe` 代码地址写成 YR 1.001 的 VA。
- **DLL 基址：不一样。** Phobos.dll 和 Ares.dll 是独立模块，实际装载基址不能混用。
- **功能范围：Phobos 很广。** 它不是少量补丁，而是覆盖对象扩展、战斗、弹道、建筑、AI、地图脚本、UI、存档和大量修复的完整引擎扩展。
- **兼容原则：地址接近不代表可叠加。** 每个新 Hook 都应按覆盖区间与 Ares/Phobos 的 Hook 和静态补丁一起审计。