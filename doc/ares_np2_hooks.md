# Ares_np2.dll Hook 功能清单与崩溃分析

> 本文档以 `Ares_np2.dll` 实际功能为准，参考其基础源码 `Ares-master`（Ares 3.0p1）。
> `Ares_np2.dll` 是 Ares 针对 **NPSE 2.0（NPatch 修改版）** 的移植版本。

---

## 一、为什么会报错（syringe.log 分析）

### 1. 先看日志里的关键事实

```
Recognized DLL: "Ares.dll"       → "not compatible with other patches" → 拒绝加载
Recognized DLL: "Ares_np2.dll"   → "Applying Ares 3.0p1" → 加载成功
Recognized DLL: "CnCNet-Spawner_C.dll" → 无握手
Done (1628 hooks added).

HandleException: Creating code hooks.
HandleException: Exception (Code: 0xC0000005 at 0x06C21A74)!
```

### 2. `Ares.dll` 为什么拒绝加载

Ares 官方版的 `SYRINGE_HANDSHAKE`（握手函数）会检查 `gamemd.exe` 的文件大小，只接受原版 YR 1.001：

| 类型 | 文件大小 |
|---|---|
| 原版 CD / TFD | `0x497110` |
| 原版 UC | `0x497FE0` |
| 官方识别的 NPatch | `0x5AB000` |

而当前的 `gamemd.exe` 是 **NPSE 2.0 修改版，大小 `0x54E000`（5562368 字节）**，不属于上面任何一类，因此被归入 `default` 分支，返回提示：

> "Found an unknown game patch. Ares 3.0p1 is not compatible with other patches."

这是**官方 Ares 的自我保护机制**——它检测到 exe 被别的补丁改过，担心 hook 地址对不上，直接拒绝，防止游戏崩溃。

### 3. 崩溃的直接原因

崩溃代码 `0xC0000005` = **访问违规（Access Violation）**，即程序跳转到了一个无效的内存地址 `0x06C21A74` 去执行。

关键点：这个地址 **不在 `gamemd.exe` 的镜像范围内**（exe 基址 `0x400000`，大小 `0x54E000`，结束于 `0x94E000`），也不在两个 DLL 的首选基址 `0x10000000` 附近。说明这是一个**重定位之后失效的函数地址**。

### 4. 最可能的两个根因（按优先级）

**① DLL 基址冲突（最可疑）**

用工具读取两个 DLL 的 PE 头发现：

| DLL | 首选基址 ImageBase |
|---|---|
| `Ares_np2.dll` | `0x10000000` |
| `CnCNet-Spawner_C.dll` | `0x10000000` |

两个 DLL 的首选加载基址**完全相同**。Syringe 同时加载它们时发生基址冲突，其中一个（`Ares_np2.dll`）被迫重定位到别处（可能就是 `0x06C20000` 附近）。

`Ares_np2.dll` 虽然带有 `.reloc` 重定位表，但如果某些 **hook 相关的绝对地址没有被登记为重定位项**，重定位后这些地址仍然指向旧的 `0x10000000` 区间，而真实代码已被挪到 `0x06C20000`，于是跳转到一个"看似有值、实际无效"的地址 → 崩溃在 `0x06C21A74`。

> 判断依据：`0x06C21A74 - 0x06C20000 = 0x1A74`，正好落在 `Ares_np2.dll` 的 `.text` 代码段内（`VA 0x1000 ~ 0x93858`），说明它很可能就是被重定位到 `0x06C20000` 的 `Ares_np2.dll` 内部地址。

**② gamemd.exe 版本不匹配**

`Ares_np2.dll` 的 hook 地址是在编译时针对**某个特定版本的 NPSE exe**硬编码的。当前 `gamemd.exe` 是 359 版本，并且之前做过"跳过菜单"jump 补丁（修改了 `0x1536A0`、`0x334CB0` 附近代码）。如果 `Ares_np2.dll` 里正好有 hook 指向这些被改动的区域，读出来的指令字节就不对了，进而算出错误的跳转目标。

### 5. 如何定位是哪一个原因

- **单独加载测试**：临时移走 `CnCNet-Spawner_C.dll`，只留 `Ares_np2.dll`。如果不再崩溃 → 是 **① 基址冲突**。
- **换版本测试**：换回 357 版（或未打 jump 补丁）的 `gamemd.exe`。如果不再崩溃 → 是 **② 版本不匹配**。

---

## 二、Ares_np2.dll 的 Hook 功能清单

> 说明：Ares 的 hook 通过 `DEFINE_HOOK(地址, 名称, 长度)` 宏实现，每个 hook 在 `gamemd.exe` 的某个地址上"打一个补丁"，把原指令替换成跳转到 Ares 自己的代码。
> 下面按 **功能模块** 分类说明，每个模块对应的就是 `Ares_np2.dll` 里的一组 hook。

### 1. 核心框架（Ares 本体）

| 文件 | Hook 数 | 功能（说人话） |
|---|---|---|
| `Ares.cpp` | 8 | 游戏启动/退出时挂载 Ares、解析命令行参数（-LOG、-NOCD 等）、去掉开屏 Logo、免 CD、CPU 指令集检测、NoCD 模式切换 |
| `Ares.Ext.cpp` | 2 | 扩展对象管理器的初始化和清理 |
| `Ares.GlobalControls.cpp` | 1 | 读取全局控制开关（调试键、AI 队列等） |
| `Ares.UISettings.cpp` | 1 | 读取界面设置（主菜单各按钮的显示/隐藏/禁用） |
| `Ares.Commands.cpp` | 1 | 注册游戏内的控制台命令 |

### 2. 装甲类型（ArmorTypes）

| 文件 | Hook 数 | 功能 |
|---|---|---|
| `Enum/ArmorTypes.cpp` | 2 | 支持在 rules 里自定义**新的装甲类型**（不再局限于原版的 11 种护甲），让武器对每种护甲的伤害比例可以自定义 |

### 3. 建筑（Building / BuildingType）

| 文件 | Hook 数 | 功能 |
|---|---|---|
| `Ext/Building/Hooks.cpp` | 19 | 建筑的通用扩展：升级、扣血、电力、超时空传送等行为的自定义 |
| `Ext/Building/Hooks.Prism.cpp` | 11 | **棱镜塔/光棱塔**：重新实现了棱镜折射链（主塔+支援塔联动、伤害叠加、光束粗细），并支持自定义支援武器 |
| `Ext/Building/Hooks.Firewall.cpp` | 16 | **防火墙建筑**：类似尤里心灵控制塔的"保护罩"，但能阻挡武器 |
| `Ext/Building/Hooks.Foundation.cpp` | 10 | 自定义建筑**地基**（占地形状），支持不规则占地 |
| `Ext/Building/Hooks.Gates.cpp` | 5 | **闸门/围墙门**：自定义门开关行为 |
| `Ext/Building/Hooks.Infiltrate.cpp` | 8 | **间谍渗透建筑**：自定义渗透后能偷什么（钱、科技、电力、雷达等） |
| `Ext/Building/Hooks.Sensor.cpp` | 11 | **传感器阵列**：自定义探测范围、反隐形能力 |
| `Ext/Building/Hooks.Trenches.cpp` | 12 | **战壕/掩体**：单位可进入战壕获得掩护 |
| `Ext/BuildingType/Hooks.cpp` | 9 | 建筑类型层面的自定义属性（建造前提、价格、电量等） |

### 4. 步兵（Infantry）

| 文件 | Hook 数 | 功能 |
|---|---|---|
| `Ext/Infantry/Hooks.cpp` | 13 | 步兵通用行为扩展（移动、攻击、进入建筑等） |
| `Ext/Infantry/Hooks.Doggie.cpp` | 4 | **警犬/军犬**：自定义嗅觉（探测间谍）、攻击方式 |
| `Ext/Infantry/Hooks.MakeInf.cpp` | 8 | **变异/转化步兵**（基因突变、心灵控制转化）：自定义转化后的单位 |
| `Ext/Infantry/Hooks.Saboteur.cpp` | 4 | **爆破手/间谍**：自定义破坏效果 |

### 5. 载具与通用单位（Techno / TechnoType）

这是 Ares 最大的模块（约 200 个 hook），涵盖所有"能动的单位"（步兵、坦克、飞机、船）。

| 文件 | Hook 数 | 功能 |
|---|---|---|
| `Ext/Techno/Hooks.cpp` | 90 | 单位的通用核心扩展：开火、转向、移动、受损、升级、被击毁等 |
| `Ext/Techno/Hooks.Alpha.cpp` | 14 | 单位**半透明**（Alpha 透明度）渲染 |
| `Ext/Techno/Hooks.Ammo.cpp` | 9 | 自定义**弹药数量**和装填 |
| `Ext/Techno/Hooks.Art.cpp` | 11 | 单位的**美术素材**（动画、图层、遮挡）自定义 |
| `Ext/Techno/Hooks.Cloak.cpp` | 11 | **隐形**系统：自定义隐形消耗、被探测条件 |
| `Ext/Techno/Hooks.Crew.cpp` | 4 | 单位被毁后**逃出的乘员** |
| `Ext/Techno/Hooks.Cursor.cpp` | 1 | 鼠标指针样式 |
| `Ext/Techno/Hooks.Deactivated.cpp` | 18 | **停电/停用**：断电后单位行为 |
| `Ext/Techno/Hooks.Firing.cpp` | 2 | 开火逻辑 |
| `Ext/Techno/Hooks.HunterSeeker.cpp` | 8 | **猎杀者无人机**（自动追踪目标的自杀式飞行器） |
| `Ext/Techno/Hooks.Insignia.cpp` | 1 | 单位上的**军衔/徽章**图标 |
| `Ext/Techno/Hooks.Prerequisites.cpp` | 6 | 建造/训练**前提条件** |
| `Ext/Techno/Hooks.Sight.cpp` | 3 | 视野范围 |
| `Ext/Techno/Hooks.Spotlights.cpp` | 15 | **探照灯**（照亮黑暗区域的光柱） |
| `Ext/Techno/Hooks.Veterancy.cpp` | 1 | 老兵等级系统 |

### 6. 武器与弹头（WeaponType / WarheadType / Bullet）

| 文件 | Hook 数 | 功能 |
|---|---|---|
| `Ext/WeaponType/Hooks.IvanBomb.cpp` | 14 | **伊万炸弹**：自定义定时炸弹的图标、爆炸伤害、能否拆除、是否溅射 |
| `Ext/WeaponType/Hooks.Wave.cpp` | 12 | **声波武器**（海豚、声波坦克）：自定义声波扩散 |
| `Ext/WeaponType/Hooks.Bolt.cpp` | 5 | **闪电**（特斯拉线圈）：自定义电弧 |
| `Ext/WeaponType/Hooks.Beam.cpp` | 2 | **光束武器** |
| `Ext/WeaponType/Hooks.RadSite.cpp` | 1 | 辐射区域 |
| `Ext/WarheadType/Hooks.Verses.cpp` | 10 | **护甲相克表**：每种弹头对每种护甲的伤害倍率自定义 |
| `Ext/WarheadType/Hooks.EMP.cpp` | 7 | **EMP 电磁脉冲**弹头 |
| `Ext/WarheadType/Hooks.Ion.cpp` | 3 | 离子炮弹头 |
| `Ext/WarheadType/Hooks.CellSpread.cpp` | 5 | 弹头的**溅射范围** |
| `Ext/Bullet/Hooks.cpp` | 12 | 子弹/炮弹的飞行、追踪行为 |

### 7. 阵营与国家（House / HouseType / Side）

| 文件 | Hook 数 | 功能 |
|---|---|---|
| `Ext/House/Hooks.cpp` | 19 | 玩家/AI 阵营的通用逻辑 |
| `Ext/House/Hooks.BasePlan.cpp` | 13 | **AI 基地规划**：AI 如何摆建筑、建基地 |
| `Ext/House/Hooks.Academy.cpp` | 8 | **军校/训练所**：单位出厂自动获得老兵等级 |
| `Ext/House/Hooks.Queue.cpp` | 7 | 建造队列 |
| `Ext/House/Hooks.Firewall.cpp` | 1 | 阵营防火墙 |
| `Ext/House/Hooks.100.cpp` | 3 | 100 倍相关修复 |
| `Ext/HouseType/Hooks.cpp` | 19 | 阵营类型（盟军/苏军/尤里）自定义 |
| `Ext/Side/Hooks.cpp` | 36 | **阵营**：自定义阵营 UI、加载画面、颜色、语音等 |

### 8. 超级武器（SWType / Misc/SWTypes）

| 文件 | Hook 数 | 功能 |
|---|---|---|
| `Ext/SWType/Hooks.cpp` | 34 | 超级武器的通用扩展（充能、释放、冷却） |
| `Ext/SWType/Hooks.Legacy.cpp` | 22 | 旧版超级武器兼容 |
| `Ext/SWType/Hooks.Targeting.cpp` | 1 | 超武目标选择 |
| `Ext/SWType/Hooks.Update.cpp` | 2 | 超武更新 |
| `Misc/SWTypes.cpp` | 1 | 超武类型管理 |

各类超级武器具体实现（在 `Misc/SWTypes/` 下）：超时空传送、超时空突击、支配者、空投舱、EMP 脉冲、防火墙、通用弹头、基因突变、猎杀者、闪电风暴、核弹、空降伞兵、护盾、侦察、声呐脉冲、间谍飞机、单位投送。

### 9. 规则与全局（Rules）

| 文件 | Hook 数 | 功能 |
|---|---|---|
| `Ext/Rules/Hooks.cpp` | 6 | 全局规则读取 |
| `Ext/Rules/Hooks.CameoList.cpp` | 33 | 建造栏**图标列表**的排序、显示 |
| `Ext/Rules/Hooks.Dropships.cpp` | 3 | 空投运输机 |

### 10. 界面与 UI（Interface / UI）

| 文件 | Hook 数 | 功能 |
|---|---|---|
| `Misc/Interface.cpp` | 17 | 游戏界面通用 |
| `Misc/Interface.Buttons.cpp` | 11 | 界面按钮 |
| `Misc/Interface.PlayerColors.cpp` | 15 | **玩家颜色**（自定义更多颜色可选） |
| `Misc/Interface.UIColors.cpp` | 21 | 界面配色主题 |
| `UI/Dialogs.cpp` | 3 | 对话框 |

### 11. Bug 修复（Bugfixes）

| 文件 | Hook 数 | 功能 |
|---|---|---|
| `Misc/Bugfixes.cpp` | 92 | **大量原版游戏 bug 的修复**（这是 Ares 的核心卖点之一） |
| `Misc/Bugfixes.Buffer.cpp` | 28 | 缓冲区溢出、内存越界类 bug 修复 |
| `Misc/Bugfixes.Perf.cpp` | 6 | 性能优化 |
| `Misc/Bugfixes.Safeguards.cpp` | 1 | 安全防护 |

### 12. 其他杂项功能（Misc）

| 文件 | Hook 数 | 功能 |
|---|---|---|
| `Misc/Actions.cpp` | 12 | 脚本**动作**（地图触发）扩展 |
| `Misc/Audio.cpp` | 4 | 音效播放 |
| `Misc/CSFLoader.cpp` | 7 | 游戏文本（CSF 字符串）加载，支持缺失文本提示 |
| `Misc/Cameos.cpp` | 7 | 单位图标（Cameo） |
| `Misc/Checksum.cpp` | 9 | 存档校验和 |
| `Misc/CopyProtection.cpp` | 7 | 免 CD / 防拷贝检查 |
| `Misc/Crates.cpp` | 8 | **箱子**（地图上的补给箱）：自定义箱子里出什么 |
| `Misc/CustomMissile.cpp` | 13 | **自定义导弹**（V3 火箭等） |
| `Misc/Debug.cpp` | 4 | 调试日志 |
| `Misc/EVAVoices.cpp` | 5 | EVA 语音（"单位就绪"等提示音） |
| `Misc/Exception.cpp` | 1 | 崩溃时的异常处理 |
| `Misc/Includes.cpp` | 2 | INI 文件包含（`#include` 语法） |
| `Misc/IniIteratorChar.cpp` | 2 | INI 解析 |
| `Misc/IniSectionIncludes.cpp` | 3 | INI 段落包含 |
| `Misc/Invalidators.cpp` | 5 | 缓存失效（修改属性后刷新相关缓存） |
| `Misc/MoviesList.cpp` | 4 | 过场动画列表 |
| `Misc/Network.cpp` | 2 | 网络联机 |
| `Misc/RMG.cpp` | 23 | **随机地图生成**（RMG）：支持沙漠地图、城市区域、道路桥梁修复 |
| `Misc/Savegame.cpp` | 8 | 存档读写 |
| `Misc/Skirmish.cpp` | 5 | 遭遇战设置 |
| `Misc/Status.cpp` | 15 | 单位状态（驻军、开火等） |
| `Misc/Surfaces.cpp` | 7 | 图像表面处理 |
| `Misc/Swizzle.cpp` | 3 | 调色板/色彩空间 |
| `Misc/TestBox.cpp` | 1 | 调试用测试框 |
| `Misc/TrajectoryHelper.cpp` | 3 | 弹道轨迹辅助 |

### 13. 战役、地图触发与队伍（Campaign / TAction / TEvent / Team）

| 文件 | Hook 数 | 功能 |
|---|---|---|
| `Ext/Campaign/Hooks*.cpp`（Body） | 3 | 战役任务 |
| `Ext/TAction/Hooks.cpp` | 1 | 地图触发**动作** |
| `Ext/TAction/Hooks.Replacements.cpp` | 1 | 动作替换 |
| `Ext/TEvent/Hooks.cpp` | 4 | 地图触发**事件** |
| `Ext/Team/Hooks.cpp` | 1 | 队伍（AI 小队） |

### 14. 地形与矿（Terrain / Tiberium）

| 文件 | Hook 数 | 功能 |
|---|---|---|
| `Ext/Terrain/Hooks.cpp` | 4 | 地形对象（树、石头等可破坏物） |
| `Ext/Tiberium/Hooks.cpp` | 4 | 泰伯利亚矿的生成、价值、伤害 |

### 15. 动画与子弹类型（AnimType / BulletType）

| 文件 | Hook 数 | 功能 |
|---|---|---|
| `Ext/AnimType/Hooks.cpp` | 3 | 动画类型扩展 |
| `Ext/BulletType/Hooks.cpp` | 2 | 子弹类型扩展 |

---

## 三、统计总结

| 分类 | 大致 Hook 数量 |
|---|---|
| 核心框架 | ~13 |
| 装甲类型 | 2 |
| 建筑相关 | ~112 |
| 步兵相关 | ~34 |
| 单位（Techno）相关 | ~199 |
| 武器/弹头/子弹 | ~75 |
| 阵营/国家 | ~120 |
| 超级武器 | ~65 |
| 规则/全局 | ~47 |
| 界面 UI | ~68 |
| Bug 修复 | ~127 |
| 其他杂项 | ~200 |
| 战役/触发/队伍 | ~15 |
| 地形/矿 | ~8 |
| 动画/子弹类型 | ~5 |

> 合计约 **1100+ 个 DEFINE_HOOK**，加上 `A_FINE_HOOK`（约 72 个）和 Syringe 内部 hook，与日志中 "1628 hooks added" 的量级一致（其中约 168 个来自 `CnCNet-Spawner_C.dll`，其余来自 `Ares_np2.dll`）。

---

## 四、一句话总结

`Ares_np2.dll` 本质上是一个**为红色警戒2尤里的复仇（NPSE 2.0 修改版）提供的"扩展平台"**，通过 1000 多个代码钩子（hook）在游戏运行时动态改写/增强原版功能，覆盖了：**新单位属性、新护甲/弹头系统、棱镜折射、隐形、EMP、自定义超级武器、AI 强化、随机地图生成、界面自定义、以及上百个原版 Bug 修复**。

而这次崩溃，**最可能的原因是 `Ares_np2.dll` 与 `CnCNet-Spawner_C.dll` 的加载基址冲突（都是 `0x10000000`），导致 Ares 被重定位后 hook 函数指针失效**；其次是 **gamemd.exe 版本（359/jump 补丁）与 Ares_np2.dll 编译时预期的版本不一致**。
