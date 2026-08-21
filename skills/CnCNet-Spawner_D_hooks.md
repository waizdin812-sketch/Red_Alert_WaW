# CnCNet-Spawner_D.ddll Hook 完整分析

本文分析的对象是仓库根目录中的 `CnCNet-Spawner_D.ddll`。这里的“Hook”可以理解为：DLL 在游戏 `gamemd.exe` 运行到某个固定位置时，先把执行权交给自己的函数，函数处理完后再让游戏继续运行。它不是独立运行的程序，而是通过 Syringe/Spawner 注入游戏进程。

## 1. 文件和统计结论

| 项目 | 结果 |
|---|---|
| 文件 | `CnCNet-Spawner_D.ddll` |
| SHA-256 | `0f47643aaaaf8a8ee50a47fe16a75e0b302671f89010a0319c4db0c88ceae4b5` |
| PE 架构 | 32 位 x86 DLL |
| 映像基址 | `0x10000000`（DLL 自己的地址，不是游戏 Hook 地址） |
| 入口点 | `0x1000D2C8`（相对 DLL 基址的 RVA） |
| 导出函数 | 151 个具名导出 |
| 生效 Hook 注册 | 164 条 |
| Hook 表 | PE 的 `.syhks00` 段，记录目标地址、覆盖字节数和处理函数 |
| 维修 Hook | 已移除；本文分析的是去维修版本 |

### 1.1 如何读表格

- **注入点**：游戏进程中的绝对虚拟地址（VA），不是 DLL 内地址。它只适用于匹配的 `gamemd.exe` 版本；换游戏版本后同一个数字可能指向完全不同的代码。
- **覆盖长度**：Syringe 在注入点替换的原始字节数。它不是处理函数的长度，也不表示功能复杂程度。
- **处理函数**：DLL 接管执行权后调用的函数名。名称来自 DLL 导出表；名称清楚的部分可以和公开 `yrpp-spawner` 源码逐条核对。
- **返回地址**：处理函数常常根据条件选择游戏原代码的不同分支。文中用“继续原流程”“跳过某段”“走修复分支”描述，而不是把内部汇编误译成用户看不懂的术语。
- **多个地址同一函数**：同一个功能可能在多个入口都需要改，例如一个网络流程有“发送前、发送中、发送后”多个位置。表中仍逐条列出，保证与 DLL 的 164 条注册一一对应。

### 1.2 总体功能分布

这个 DLL 的核心不是“维修”，而是 CnCNet/Spawner 的启动、联机、观察者、存档、随机地图、画面兼容、统计和稳定性支持。可以把它看成一层“联机启动器 + 兼容性补丁”。

| 功能组 | Hook 数 | 普通玩家看到的结果 |
|---|---:|---|
| 启动、资源和自定义事件 | 10 | 读取命令行/配置，加载 DLL 自带界面资源，支持额外网络事件 |
| RA2 模式和任务判定 | 2 | RA2 模式下的单位任务、电力与“全灭”判定更符合预期 |
| 崩溃、画面和性能修复 | 19 | 少崩溃、避免小地图黑边和低帧率时不必要地关闭特效 |
| 镜头、聊天和输入 | 12 | 可禁用边缘滚屏、聊天和等待界面的误操作 |
| 观察者和伪装可见性 | 30 | 观察者可以看见/选择更多对象，旁观界面信息更完整 |
| 存档、退出、分辨率和 MIX | 18 | 存档放到指定目录，快速退出，高清分辨率和自定义 MIX |
| Protocol Zero 网络延迟 | 10 | 根据玩家网络状况动态调整联机节奏 |
| 快速匹配、随机地图和 Spawner 初始化 | 12 | 隐藏玩家名、使用种子、加载 CnCNet 配置 |
| 失败、自动存档和场景流程 | 16 | 观察者/队友失败不马上结束比赛，支持自动存档和 SPAWN.INI |
| 统计和结束时间 | 18 | 输出 `stats.dmp`，补充地图、玩家、盟友和结果字段 |
| 调试断言 | 2 | 在错误对象进入绘制层时尽早暴露问题 |
| 定制/混淆处理函数 | 6 个函数、15 条地址 | 只能确认注入范围，不能从公开源码确定内部逻辑 |

### 1.3 证据来源和可信度

本文没有把文件名或函数名当作唯一证据，采用了以下交叉核对方法：

1. 直接解析 D 版 DLL 的 PE 节表、导出表和 `.syhks00`，得到实际生效的 164 条记录。文档中的地址、覆盖长度和名称都来自二进制本身。
2. DLL 内的 CodeView 信息表明其工程路径为 `G:\Phobos\Spawner\yrpp-spawner\Release-CnCNetYR-Hardened\CnCNet-Spawner.pdb`，与公开的 `CnCNet/yrpp-spawner` 工程结构一致。
3. 对有公开源码的处理函数，使用 `DEFINE_HOOK(地址, 名称, 长度)` 和函数体核对注入点、条件和返回分支。公开仓库参考提交为 `816f1ba982663ff9de20d0de60d4e2315c256c1e`；DLL 产品版本为 `0.0.0.15`。
4. 对公开源码不存在的两条箱子地形修复，只按导出名称和注入位置解释，可信度为“中”。
5. 对随机字符串名称的最后 15 条记录，只陈述二进制能证明的事实，可信度为“低/待动态验证”。

因此，本文可按下列方式理解：

| 可信度 | 范围 | 含义 |
|---|---|---|
| 高 | #1-15、#18-149 | 注入点、名称和公开源码函数体能够相互印证。 |
| 中 | #16-17 | 注入点和处理函数名确定，具体细节主要根据名称和所在游戏流程判断。 |
| 低/待验证 | #150-164 | 注入点和注册关系确定，但私有处理函数的真实业务逻辑没有公开证据。 |

### 1.4 本文统计的“Hook”边界

本文逐条清点的是 `.syhks00` 中由 Syringe 安装的 164 条运行时 Hook。DLL 还包含 `.patch` 段，并且一些启动 Hook 会继续写入 `JMP`、`CALL` 或固定字节补丁；这些属于“由 Hook 触发的一次性静态补丁”，不是额外的 `.syhks00` Hook 记录。相关玩家可见效果已经在 `WinMain_Ra2ModePatches`、`WinMain_NoCDPatches`、`WinMain_VideoModePatches` 和 `WinMain_SpawnerInit` 等条目中说明，但不会为了凑数量把一条启动 Hook 内部的每次写内存重复计为 Hook。

## 2. 启动、资源和自定义事件

这一组负责让 DLL 自己的资源、命令行参数、配置文件和额外网络事件接入游戏。对玩家来说，效果主要表现为 Spawner 参数生效、额外联机协议可用，而不是改变单位属性。

### 2.1 逐条 Hook

| # | 注入点 | 覆盖 | 处理函数 | 注入功能（白话） |
|---:|---:|---:|---|---|
| 1 | `0x004A3B4B` | 9 | `FetchResource` | 游戏要找对话框、按钮或图片时，先在这个 DLL 里找；找到就使用 DLL 的资源，找不到才回到游戏原资源。这样 Spawner 可以加入自己的界面。 |
| 2 | `0x00609299` | 5 | `UI_IsStaticAndOrOwnerDraw_MultiplayerGameOptionsDialog` | 告诉游戏，多人游戏选项窗口中的 1314、1313、1311 号控件需要由自定义绘制逻辑处理，避免按钮/文本被当作普通静态控件。 |
| 3 | `0x007CD810` | 9 | `ExeRun` | 游戏进入主运行流程时调用 Spawner 的初始化运行代码。它是 DLL 真正开始参与游戏的总入口之一。 |
| 4 | `0x0052F639` | 5 | `ParseCommandLine` | 游戏解析启动命令时，额外读取 Spawner 的参数，例如 `-SPAWN`、地图、存档或联机选项。 |
| 5 | `0x006BC0D7` | 5 | `WinMain_LoadSettings` | 游戏启动加载设置时，读取 Spawner/INI 配置并应用静态选项。玩家在配置文件里写的开关由此生效。 |
| 6 | `0x004C6CC8` | 5 | `Networking_RespondToEvent` | 收到一个网络事件时，先检查它是不是 Spawner 自定义事件；如果是，就交给自定义协议处理。普通游戏事件仍走原流程。 |
| 7 | `0x0064B6FE` | 6 | `sub_64B660_GetEventSize` | 游戏询问网络事件有多大时，为额外事件提供正确的数据长度，防止读取少了或多读了。 |
| 8 | `0x0064BE7D` | 6 | `sub_64BDD0_GetEventSize1` | 另一处事件大小计算入口；对同一类自定义事件写入正确大小。 |
| 9 | `0x0064C30E` | 6 | `sub_64BDD0_GetEventSize2` | 第三处事件大小计算入口；保证事件在队列/执行列表中仍被正确分配空间。 |
| 10 | `0x006BD7CB` | 5 | `WinMain_Ra2ModePatches` | 启动阶段判断是否进入 RA2 模式，并一次性应用 RA2 兼容补丁，例如界面、混合包、选择规则和部分单位行为。这个地址还被 `WinMain_NoCDPatches`、`WinMain_VideoModePatches` 复用，属于多个 Hook 叠加的位置。 |

### 2.2 RA2 模式和任务判断

| # | 注入点 | 覆盖 | 处理函数 | 注入功能（白话） |
|---:|---:|---:|---|---|
| 11 | `0x0073E3DB` | 6 | `UnitClass_MissionUnload__CheckPowerBeforeOrePurifier` | 单位卸载到矿石净化器时重新检查电力。RA2 模式下低电力时不应错误地把净化器当成完全失效；非 RA2 模式保持原逻辑。 |
| 12 | `0x0071F1A2` | 6 | `TEventClass_Execute_AllDestroyed` | 战役“全部消灭”判定会额外检查仍在运输工具里的步兵以及仍在活动列表中的飞机。这样画面上暂时看不到单位时，不会过早判定玩家全灭。 |

> 本版本没有维修相关的 4 条 Hook：`TechnoClass_WhatAction__AllowAlliesRepair`、`UnitClass_WhatAction__AllowRepairFlyMZone_Prefix`（两个入口）和 `UnitClass_WhatAction__AllowRepairFlyMZone_Suffix` 已从 `.syhks00` 中删除。因此本文不会把它们误列为 D 版功能。

## 3. 稳定性、地图边界和画面性能

这一组大多是“发生异常时走安全出口”的补丁。它们通常不改变正常玩法，只在遇到空对象、错误地图、低帧率或小地图尺寸时介入。

| # | 注入点 | 覆盖 | 处理函数 | 注入功能（白话） |
|---:|---:|---:|---|---|
| 13 | `0x00648CCC` | 6 | `WaitForPlayers_RemoveFocusFromLeaveGameBtn` | 等待其他玩家时取消“离开游戏”按钮的键盘焦点，避免玩家按空格或回车误触退出。 |
| 14 | `0x00649851` | 5 | `WaitForPlayers_OnlineOptimizations` | 等待联机玩家时短暂让出 CPU 时间，减少等待窗口占满处理器导致的卡顿。 |
| 15 | `0x0055E08F` | 5 | `KeyboardProcess_PressTab` | 按 Tab 时打开正确的简报窗口：战役打开战役简报，其他模式打开对应的游戏信息窗口。 |
| 16 | `0x004A1BE8` | 7 | `CrateClass_GetCrate_FixLandType` | 创建箱子时修正它所在格子的地形属性，避免箱子放置在特殊地形后留下错误地形信息。 |
| 17 | `0x0056C1D3` | 7 | `MapClass_RemoveCrate_Campaign_FixLandType` | 战役移除箱子时同步恢复地形属性，避免箱子消失后地面仍被当作原来的特殊地形。 |
| 18 | `0x006D4934` | 6 | `Tactical_Render_OverlapForeignMap` | 地图比窗口小时，用黑色填充地图以外的区域，避免游戏把上一帧画面或无关内容显示在边缘。 |
| 19 | `0x006FCA26` | 6 | `TechnoClass_CanFire_RevertAresOpenTopCloakFix` | 修正 Ares 与 Spawner 对“开顶运输工具开火是否显形”的冲突，按武器的显形要求检查单位隐形状态。 |
| 20 | `0x00727B44` | 6 | `TriggerTypeClass_ComputeCRC_FixCrash` | 触发器计算校验值时如果房屋类型为空，直接走安全分支，避免空指针崩溃。 |
| 21 | `0x0070F82A` | 7 | `TechnoClass_GetMyOwner_FixCrash` | 单位没有捕获管理器时不再继续访问不存在的对象，避免特定单位/占领状态下崩溃。 |
| 22 | `0x006F49D8` | 6 | `TechnoClass_Revealed_FixCrash` | 单位所属房屋为空时跳过显形检查，避免打开地图或观察者视角时崩溃。 |
| 23 | `0x0070AF6C` | 9 | `TechnoClass_70AF50_FixCrash` | 相关单位指针为空时跳过后续处理，防止对象已经销毁但仍被访问。 |
| 24 | `0x0065DC17` | 6 | `DoReinforcements_FixCrash` | 增援所属房屋为空时返回空结果，不再继续创建增援，避免坏存档或异常触发器导致崩溃。 |
| 25 | `0x006BE068` | 7 | `TopLevelExceptionHandler` | 在游戏最外层异常处理处识别几个已知崩溃位置：缺少 90 号路径点、画面取像素失败、键盘命令异常以及尤里控制建筑后死亡等情况，尝试跳过坏指令继续运行。无法处理的异常仍交给游戏正常崩溃处理。 |
| 26 | `0x0048A634` | 5 | `FlashBangWarheadAt_Details` | 根据实际帧率和游戏速度决定是否绘制闪光弹细节；低帧率不是玩家主动选择的低速时才减少效果。 |
| 27 | `0x005FF86E` | 5 | `SpotlightClass_Draw_Details` | 同上，控制探照灯特效是否绘制。 |
| 28 | `0x00422FCC` | 5 | `AnimClass_Draw_Details` | 同上，控制动画细节是否绘制。 |
| 29 | `0x00550BCA` | 5 | `LaserDrawClass_Draw_InHouseColor_Details` | 同上，控制激光的完整视觉效果，而不是在卡顿时强制画成简化线条。 |
| 30 | `0x0062CEC9` | 5 | `ParticleClass_Draw_Details` | 同上，控制粒子效果是否因低帧率被关闭。 |
| 31 | `0x006D7847` | 5 | `TacticalClass_DrawPixelEffects_Details` | 同上，控制战场像素特效。六个 Details Hook 共同改善“游戏速度较慢但仍有足够帧率时特效被错误关闭”的问题。 |

## 4. 镜头、聊天和输入

| # | 注入点 | 覆盖 | 处理函数 | 注入功能（白话） |
|---:|---:|---:|---|---|
| 32 | `0x00692DD8` | 7 | `ScrollClass_DisableEdgeScrolling1` | 根据配置决定是否关闭鼠标碰到屏幕边缘时自动移动地图。 |
| 33 | `0x00692DFA` | 5 | `ScrollClass_DisableEdgeScrolling2` | 同一边缘滚屏功能的第二个判断入口。 |
| 34 | `0x00692E34` | 6 | `ScrollClass_DisableEdgeScrolling3` | 同一边缘滚屏功能的第三个判断入口；三个地址必须一起处理才能完整关闭。 |
| 35 | `0x0055EF38` | 6 | `MessageSend_DisableChat` | 配置禁用聊天时不发送聊天数据，并每隔一段时间提示“Chat is disabled”。未启用时完全走原发送逻辑。 |
| 36 | `0x0048D97E` | 5 | `NetworkCallBack_NetMessage_Sound` | 收到被过滤的聊天消息时不播放提示音，避免玩家听到一条实际上没有显示的消息。 |
| 37 | `0x00657F8E` | 5 | `RadarClass_Diplomacy_DisableChatToggleUI` | 在外交界面把聊天复选框设为不可用状态，和全局禁用聊天保持一致。 |
| 38 | `0x00657FDB` | 5 | `RadarClass_Diplomacy_ForceDisabledChatVisualOff` | 强制把禁用聊天的复选框显示为未勾选，避免“看起来打开、实际关闭”的矛盾。 |
| 39 | `0x0055DDA5` | 5 | `MainLoop_AfterRender_DisableChat` | 每帧重新清空聊天许可表，防止玩家在其他菜单中又把聊天打开。该地址同时是 Protocol Zero 的发送入口。 |
| 40 | `0x0048D92B` | 5 | `NetworkCallBack_NetMessage_Print` | 收到聊天包时按发送者房屋和聊天屏蔽表决定是否显示；还把发送者名称转换为正确的 Unicode/房屋名称。禁用聊天时直接跳过显示。 |
| 41 | `0x0048D95B` | 6 | `NetworkCallBack_NetMessage_SetColor` | 用发送者对应的房屋颜色设置聊天文字颜色。 |
| 42 | `0x0055EDD2` | 5 | `MessageInput_Write` | 发送自己输入的消息前，把当前玩家的 Unicode 名称和房屋编号写入网络包。 |
| 43 | `0x0055F0A8` | 5 | `MessageInput_Print` | 在本地聊天输入/回显时使用正确的 Unicode 玩家名称，避免中文或特殊字符乱码。 |

## 5. 启动补丁、观察者界面和高清显示

| # | 注入点 | 覆盖 | 处理函数 | 注入功能（白话） |
|---:|---:|---:|---|---|
| 44 | `0x006BD7CB` | 5 | `WinMain_NoCDPatches` | Spawner 启用、配置要求免 CD 或未检测到光驱时，应用免 CD 补丁，让游戏直接从硬盘/MIX 读取资源。与 #10、#85 共用注入点。 |
| 45 | `0x005D69BF` | 5 | `MPGameMode__AssignStartingPositions_SetObserverSpawn` | 观察者不占用正常玩家出生点，也不会被强行分配基地位置。 |
| 46 | `0x005C98E5` | 6 | `MultiplayerScore__5C98A0_SkipObserverScore` | 观察者不显示为可计分的普通玩家，避免旁观者出现在胜负排名中。 |
| 47 | `0x006583B2` | 5 | `RadarClass__658330_SetObserverColorScheme` | 外交界面中观察者使用浅灰色，而不是被误显示成某个阵营颜色。 |
| 48 | `0x00658473` | 5 | `RadarClass__658330_SetObserverFlag` | 已失败且原本是观察者的玩家使用观察者旗帜图标。 |
| 49 | `0x004E20BA` | 5 | `GameControlsClass__SomeDialog` | 允许遭遇战观察者控制游戏速度；如果配置禁用游戏速度控制，则优先禁止。 |
| 50 | `0x005533E0` | 5 | `LoadProgressMgr__Draw_SetBackground` | 当前玩家是观察者时，加载画面跳过普通玩家背景处理。 |
| 51 | `0x005539E4` | 5 | `LoadProgressMgr__Draw_LoadBriefing` | 观察者加载画面跳过不适用的战役简报。 |
| 52 | `0x005536A0` | 5 | `LoadProgressMgr__Draw_CountryName` | 观察者加载画面不显示一个虚假的国家/阵营名称。 |
| 53 | `0x006439F4` | 6 | `ProgressScreenClass__643720` | 非战役模式允许观察者使用正确的加载画面旗帜。 |
| 54 | `0x00642B60` | 5 | `ProgressScreenClass__LoadTextColor3` | 非战役模式使用观察者对应的加载文字颜色。 |
| 55 | `0x00642BC3` | 5 | `ProgressScreenClass__GetPlayerColorSchemes` | 非战役模式使用正确的观察者玩家颜色。 |
| 56 | `0x006A557A` | 5 | `SidebarClass__InitIO` | 遭遇战中允许观察者打开侧边栏。 |
| 57 | `0x006A55AB` | 10 | `SidebarClass__InitIO_ShowHouseOnObserverSidebar1` | 观察者侧边栏显示可观察的真人玩家；被标记为被动或初始观察者的房屋不显示。AI 是否显示由配置决定。 |
| 58 | `0x006A57E2` | 10 | `SidebarClass__InitIO_ShowHouseOnObserverSidebar2` | 侧边栏另一处列表使用同样的显示规则，避免上下两部分不一致。 |
| 59 | `0x00692540` | 5 | `ScrollClass_Coordthing_TechnoClass_Cloak` | 观察者和互为盟友的玩家可以在地图坐标提示/鼠标指针处理中看到隐形单位。 |
| 60 | `0x006925AA` | 6 | `ScrollClass_Coordthing_BuildingClass_Cloak` | 上一条规则对隐形建筑也生效。 |
| 61 | `0x006DA412` | 6 | `Tactical_SelectAt_Cloak` | 观察者和互盟玩家可以点击选中隐形对象；普通玩家仍需传感器或其他显形条件。 |
| 62 | `0x006F4F19` | 6 | `TechnoClass_6F4EB0_Cloak` | 已经选中的隐形对象不会因为普通显形检查而立刻被取消选择。 |
| 63 | `0x004ABE3C` | 10 | `DisplayClass_MouseLeftRelease_Cloak` | 鼠标松开时，观察者、互盟玩家或传感器可见对象保持选中；其他不可见对象取消选择。 |
| 64 | `0x0070D386` | 10 | `TechnoClass_Radar_Cloak` | 观察者、互盟玩家或传感器可见的隐形单位可以显示在雷达上。 |
| 65 | `0x004AE62B` | 5 | `DisplayClass_HelpText_Cloak` | 对上述可见隐形对象显示鼠标提示/名称，而不是显示“不可见”。 |
| 66 | `0x004DEDC3` | 6 | `FootClass_GetImageData_Disguise` | 观察者能看到间谍/幻影的真实外观，而不是伪装后的图像。 |
| 67 | `0x0051F2F3` | 6 | `InfantryClass_FullName_Disguise` | 观察者能看到伪装步兵的真实名称。 |
| 68 | `0x0070EE6A` | 6 | `TechnoClass_DisguiseBeenSeen` | 观察者视角下伪装单位按“已被看见”处理，显示真实状态。 |
| 69 | `0x007467CA` | 5 | `UnitClass_CantTargetDisguise` | 观察者可以选择/指定伪装单位作为目标，普通玩家继续遵守伪装限制。 |
| 70 | `0x006F677D` | 5 | `TechnoClass_DrawSelection_Observer1` | 观察者可以看到单位选择框中的状态小图标（pips）。 |
| 71 | `0x006F6A58` | 6 | `TechnoClass_DrawSelection_Observer2` | 选择框绘制的另一条路径也显示观察者所需的状态小图标。 |
| 72 | `0x00703A09` | 7 | `TechnoClass_VisualCharacter_CloakVisibility` | 观察者看隐形单位时使用半透明/阴影式视觉；普通玩家仍按盟友关系判断。 |
| 73 | `0x0045455B` | 5 | `BuildingClass_VisualCharacter_CloakVisibility` | 上一条规则对隐形建筑同样适用。 |

## 6. 快速退出、存档、分辨率和自定义 MIX

| # | 注入点 | 覆盖 | 处理函数 | 注入功能（白话） |
|---:|---:|---:|---|---|
| 74 | `0x0077786B` | 5 | `MainWindowProc_HandleRageQuit` | 配置启用快速退出时，关闭窗口会在联机比赛中发送“失败/退出”事件后离开；不在比赛中则直接退出程序。 |
| 75 | `0x00623125` | 5 | `OwnerDrawLoop_HandleRageQuit` | 快速退出状态下跳过等待绘制流程，让窗口及时关闭。 |
| 76 | `0x0067E475` | 5 | `LoadGame_SGInSubdir` | 读取存档时把文件名改成配置的 `SavedGameDir\文件名`。 |
| 77 | `0x00559EB0` | 5 | `DeleteSave_SGInSubdir` | 删除存档时使用同一个子目录，避免删错根目录中的同名文件。 |
| 78 | `0x0067CF11` | 5 | `SaveGame_SGInSubdir` | 保存前自动创建存档目录，并把存档写入该目录。 |
| 79 | `0x0055961C` | 5 | `LoadOptionsClass_RandomFilename_SGInSubdir` | 生成候选存档名时也加上存档目录。 |
| 80 | `0x005592D2` | 5 | `LoadOptionsClass_Dialog_SGInSubdir` | 存档对话框检查空闲文件名时使用存档目录。 |
| 81 | `0x00559C98` | 11 | `LoadOptionsClass_HasSaves_SGInSubdir` | “是否有存档”按钮检查配置目录，而不是只检查默认目录。 |
| 82 | `0x00559886` | 8 | `LoadOptionsClass_FillList_SGInSubdir` | 存档列表扫描配置目录并填充文件列表。 |
| 83 | `0x0067FD26` | 5 | `LoadOptionsClass_ReadSaveInfo_SGInSubdir` | 读取存档简介/版本信息时使用配置目录。 |
| 84 | `0x005C9720` | 8 | `MPScore_Present_SkipScoreScreen` | `SkipScoreScreen` 配置打开时，联机比赛结束后跳过成绩动画/成绩页。 |
| 85 | `0x006BD7CB` | 5 | `WinMain_VideoModePatches` | Spawner 启用时允许更多高清分辨率、修正界面尺寸、统一使用安全的 blit 路径，并跳过加载时多余背景绘制。 |
| 86 | `0x006BC14D` | 5 | `WinMain_ReadScreenResolutionFromIni` | 当分辨率至少为 800×600 时，把窗口布局尺寸同步为实际屏幕尺寸。 |
| 87 | `0x00640CE2` | 5 | `PreviewClass_DrawMap` | 按当前分辨率重新计算地图预览框的位置和大小，避免预览图偏移。 |
| 88 | `0x0060C43B` | 5 | `EnumChildProc_60C0C0` | 调整窗口子控件的矩形区域，使 800×600 设计界面在更大分辨率下居中。 |
| 89 | `0x006076A4` | 7 | `ScoreScreen_Draw__SkipAnim` | 联机或失败玩家的成绩/加载界面跳过按钮动画，减少卡顿和等待。战役中仍保留胜利玩家的正常动画。 |
| 90 | `0x006BE9BD` | 6 | `ProgEnd_CustomMixes` | 游戏结束时释放 `ra2mode.mix` 和 `cncnet.mix`，防止下一局重复打开或内存泄漏。 |
| 91 | `0x006BD7DC` | 5 | `InitBootstrapMixFiles_CustomMixes` | 初始化资源时加载 CnCNet MIX；RA2 模式开启时额外加载 `ra2mode.mix`。 |

## 7. Protocol Zero：动态网络延迟调整

Protocol Zero 不是提高本地帧率的功能，而是根据各玩家的响应时间调整联机“允许提前多少帧”。网络较差时，系统提高容忍度，减少因为某一位玩家延迟而频繁停顿；代价是输入反馈可能变慢一些。

| # | 注入点 | 覆盖 | 处理函数 | 注入功能（白话） |
|---:|---:|---:|---|---|
| 92 | `0x0055DDA0` | 5 | `MainLoop_AfterRender__ProtocolZero` | 每帧绘制后，按时间间隔发送本机网络响应时间。与聊天的 #39 只差一个字节，属于相邻的两个叠加 Hook。 |
| 93 | `0x00647BEB` | 9 | `QueueAIMultiplayer__ProtocolZero1` | Protocol Zero 开启时改变多人事件队列的分支，使新的延迟控制逻辑接管。 |
| 94 | `0x00647EB4` | 8 | `QueueAIMultiplayer__ProtocolZero2` | 把网络帧发送频率和当前帧写入事件队列。 |
| 95 | `0x00647DF2` | 5 | `QueueAIMultiplayer__ProtocolZero3` | 将当前允许的最大提前帧数写入网络计算。 |
| 96 | `0x004C8011` | 8 | `EventClassExecute__ProtocolZero` | 执行网络事件时，允许 Protocol Zero 的自定义响应时间事件进入处理。 |
| 97 | `0x0064C598` | 6 | `ExecuteDoList__ProtocolZero` | 执行事件列表时过滤空事件、时间处理事件和响应时间事件，避免它们被普通游戏逻辑重复处理。 |
| 98 | `0x0064771D` | 5 | `QueueAIMultiplayer__ProtocolZero_SetTiming` | 记录网络重试间隔、超时和当前延迟等级，便于动态调整和日志诊断。 |
| 99 | `0x00647E6B` | 5 | `QueueAIMultiplayer__ProtocolZero_SetTiming` | 上一功能在另一个重试计算入口的 Hook。 |
| 100 | `0x006476CB` | 5 | `QueueAIMultiplayer__ProtocolZero_ResponseTime` | 在一个响应时间计算入口使用全体玩家中最差的最大提前帧数。 |
| 101 | `0x00647CC5` | 5 | `QueueAIMultiplayer__ProtocolZero_ResponseTime` | 上一功能在另一个响应时间入口的 Hook。 |

## 8. 快速匹配、随机地图和 Spawner 初始化

| # | 注入点 | 覆盖 | 处理函数 | 注入功能（白话） |
|---:|---:|---:|---|---|
| 102 | `0x00643AA5` | 8 | `ProgressScreenClass_643720_HideName` | 快速匹配时把加载画面的玩家名统一显示为 `Player`，避免在匹配过程中暴露真实名称。 |
| 103 | `0x0065837A` | 6 | `RadarClass_658330_HideName` | 快速匹配外交界面隐藏真实玩家名。 |
| 104 | `0x0064B156` | 9 | `ModeLessDialog_64AE50_HideName` | 快速匹配的无模式对话框隐藏真实玩家名。 |
| 105 | `0x00648EA8` | 6 | `WaitForPlayers_HideName` | 等待玩家窗口同样显示通用名称。 |
| 106 | `0x006849C9` | 5 | `ReadScenario_RandomMap` | 读取场景后，如果场景标记为随机地图，跳过不适用的固定地图读取路径。 |
| 107 | `0x00686C48` | 8 | `ReadScenarioINI_RandomMap` | 从场景 INI 读取 `RandomMap` 标志；让 Spawner 生成的随机地图真正走随机地图流程。 |
| 108 | `0x00688564` | 6 | `ScenStruct_ScenStruct_RandomMap` | 随机地图不再使用原版有问题的固定出生点读取逻辑，因为出生点保存在另一套数据中。 |
| 109 | `0x005997AB` | 9 | `MapGeneratorClass_Init_RandomMap` | 随机地图生成时额外读取当前场景/任务 INI，以便单位、规则和任务自定义设置生效。 |
| 110 | `0x00597B76` | 6 | `MapSeedClass_LoadMap_RandomMap` | 使用 `spawn.ini` 中的种子，而不是地图文件内的种子；相同种子可以复现相同随机地图。 |
| 111 | `0x006BD7C5` | 6 | `WinMain_SpawnerInit` | Spawner 总初始化：安装联机、房屋分配、跳过开场、合作模式、连接超时、地图文件过滤等运行时补丁。 |
| 112 | `0x0065812E` | 6 | `RadarClass__DiplomacyDialog_UIGameMode` | 外交界面优先显示 `spawn.ini` 指定的 UI 游戏模式名称；未指定时显示游戏原有模式名。 |
| 113 | `0x00689669` | 6 | `ScenarioClass_Load_Suffix` | 读入新场景后清掉上一场的 UI 游戏模式名称，避免下一局继承旧显示文本。 |

## 9. 失败判定、自动存档和场景流程

| # | 注入点 | 覆盖 | 处理函数 | 注入功能（白话） |
|---:|---:|---:|---|---|
| 114 | `0x004FC0B6` | 5 | `HouseClass__MPlayerDefeated_SaveArgument` | 在多人失败处理开始时保存当前房屋对象，供后续多个判断共同使用。 |
| 115 | `0x004FC332` | 5 | `HouseClass__MPlayerDefeated_SkipObserver` | 如果失败的是观察者，跳过普通玩家的比赛结束处理。 |
| 116 | `0x004FC262` | 6 | `HouseClass__MPlayerDefeated_SkipObserver` | 同一规则在另一个失败流程入口的 Hook。 |
| 117 | `0x004FC551` | 5 | `HouseClass__MPlayerDefeated_NoEnemies` | 玩家失败但仍有存活的互盟队友时，不立即结束比赛；根据配置可把失败玩家转为观察者。 |
| 118 | `0x004FC57C` | 7 | `HouseClass__MPlayerDefeated_CheckAliveAndHumans` | 重新检查仍存活的单位、真人玩家和“允许没有真人继续”的配置，避免 AI/观察者导致比赛过早结束。 |
| 119 | `0x00624271` | 5 | `SomeFunc_InterceptMainLoop` | 主循环入口之一：调用 Spawner 的每帧逻辑，再执行循环结束后的处理。 |
| 120 | `0x00623D72` | 5 | `SomeFunc_InterceptMainLoop` | 主循环入口之二，共享同一处理函数。 |
| 121 | `0x0062314E` | 5 | `SomeFunc_InterceptMainLoop` | 主循环入口之三，共享同一处理函数。 |
| 122 | `0x0060D407` | 5 | `SomeFunc_InterceptMainLoop` | 主循环入口之四，共享同一处理函数。 |
| 123 | `0x00608206` | 5 | `SomeFunc_InterceptMainLoop` | 主循环入口之五，共享同一处理函数。 |
| 124 | `0x0048CE8A` | 5 | `SomeFunc_InterceptMainLoop` | 主循环入口之六，共享同一处理函数。六处一起保证自动存档、网络轮询和启动器后台任务不漏帧。 |
| 125 | `0x0052DAEF` | 5 | `Game_Start_ResetGlobal` | 新一局开始时重置自动存档标志、下一次存档帧数和循环编号，避免沿用上一局状态。 |
| 126 | `0x00686B20` | 6 | `INIClass_ReadScenario_AutoSave` | 场景 INI 读完后安排下一次自动存档时间。 |
| 127 | `0x004C7A14` | 5 | `EventClass_RespondToEvent_SaveGame` | 游戏收到保存事件时交给 Spawner 处理，支持自动存档和联机存档时机。 |
| 128 | `0x0067E6DA` | 6 | `LoadGame_AfterInit` | 读取存档后重新加载信标/标记图像；原版只在新场景初始化时加载，直接读档会缺少这些图像。 |
| 129 | `0x00686A9E` | 6 | `ReadScenario_InitSomeThings_SpecialHouseIsAlly` | 根据配置决定特殊房屋是否与所有玩家结盟。 |

## 10. 统计、结果和网络数据

统计 Hook 只有在 `WriteStatistics` 打开且不是战役模式时才写本地统计；部分发送路径在 Internet 模式下仍需保留，以维持联机协议。

| DLL 序号 | 注入点 | 覆盖 | 处理函数 | 注入功能（白话） |
|---:|---:|---:|---|---|
| 130 | `0x006C856C` | 5 | `SendStatisticsPacket_WriteStatisticsDump` | 将完整统计数据包保存到 `stats.dmp`，并标记统计包已写出。 |
| 131 | `0x006C73F8` | 6 | `SendStatisticsPacket_HouseFilter` | 统计中排除观察者和被动房屋，只统计真正参战的玩家/AI。 |
| 132 | `0x006C7053` | 6 | `SendStatisticsPacket_SaveGameStockKeepingUnit` | 统计字段使用存档/游戏 SKU，而不是错误的旧字段。 |
| 133 | `0x006C735E` | 5 | `SendStatisticsPacket_AddField_HASH` | 给统计包补充地图显示名 `SCEN` 和地图哈希 `HASH`，方便识别地图版本。 |
| 134 | `0x006C7921` | 6 | `SendStatisticsPacket_AddField_MyId` | 给当前玩家写入 `MYID`，并预留网络密钥字段。 |
| 135 | `0x006C7989` | 6 | `SendStatisticsPacket_AddField_ALY` | 为每个玩家写入盟友关系 `ALY*` 和出生位置 `BSP*`。 |
| 136 | `0x006C882A` | 6 | `RegisterGameEndTime_CorrectDuration` | 使用场景真正开始时间计算比赛持续时长，而不是把加载时间算进去。 |
| 137 | `0x00448524` | 7 | `BuildingClass_Captured_SendStatistics` | 建筑被占领时，在统计启用或 Internet 模式下保留结果事件。 |
| 138 | `0x0055D0FB` | 5 | `AuxLoop_SendStatistics_1` | 辅助循环统计发送路径一。 |
| 139 | `0x0055D189` | 5 | `AuxLoop_SendStatistics_2` | 辅助循环统计发送路径二。 |
| 140 | `0x0064C7FA` | 6 | `ExecuteDoList_SendStatistics_1` | 执行事件列表时保留统计事件路径一。 |
| 141 | `0x0064C81E` | 6 | `ExecuteDoList_SendStatistics_2` | 执行事件列表时保留统计事件路径二。 |
| 142 | `0x0064C84B` | 5 | `ExecuteDoList_SendStatistics_3` | 事件列表处理到统计阶段时登记结束时间并发送统计包。 |
| 143 | `0x00647AE8` | 7 | `QueueAIMultiplayer_SendStatistics_1` | 多人 AI 事件队列统计路径一。 |
| 144 | `0x0064823C` | 5 | `QueueAIMultiplayer_SendStatistics_2` | 多人 AI 事件队列统计路径二，同时记录 DoList 执行失败日志。 |
| 145 | `0x0064827D` | 6 | `QueueAIMultiplayer_SendStatistics_3` | 多人 AI 事件队列统计路径三。 |
| 146 | `0x00648089` | 5 | `QueueAIMultiplayer_SendStatistics_4` | 多人 AI 事件队列统计路径四。 |
| 147 | `0x0064B2E4` | 7 | `KickPlayerNow_SendStatistics` | 踢出玩家时保留统计/结果发送路径，避免结果文件缺少该玩家的退出信息。 |

## 11. 调试断言和定制/混淆函数

### 11.1 可确认的调试 Hook

| DLL 序号 | 注入点 | 覆盖 | 处理函数 | 注入功能（白话） |
|---:|---:|---:|---|---|
| 148 | `0x005519BB` | 5 | `LayerClass_Submit_NullPointerCrash` | 向游戏图层提交对象时检查空指针；如果为空，在调试构建中主动触发断言/崩溃，便于开发者定位错误，而不是悄悄继续导致更难追踪的损坏。 |
| 149 | `0x00551A1A` | 5 | `LayerClass_Submit_NullPointerCrash2` | 同一空指针检查在另一个图层提交入口的版本。 |

### 11.2 7 个定制函数、15 条实际记录

以下名称明显是随机字符串，不是可读的功能名。它们通常来自私有构建、定制补丁或故意隐藏的导出名。公开 `yrpp-spawner` 源码和 DLL 资源中都没有对应实现，因此不能把它们猜成“反作弊”“存档”或“维修”。能确认的只有注入点、覆盖长度，以及它们与相邻已知流程的关系。

| DLL 序号 | 注入点 | 覆盖 | 混淆处理函数 | 当前能可靠说什么 |
|---:|---:|---:|---|---|
| 150 | `0x0067E6DA` | 6 | `FJ39YJD754G7EH458DH` | 与已知 `LoadGame_AfterInit` 使用同一注入点。它很可能是同一位置的另一个私有处理函数或重复注册；不能仅凭名字判定它做了什么。 |
| 151 | `0x0064A0E4` | 5 | `DJJ83UN78EG23K69NR47DH` | 位于游戏事件/网络处理代码区附近；公开源码没有该入口，具体作用需对该版本 `gamemd.exe` 做反汇编或运行跟踪。 |
| 152 | `0x0064BE75` | 8 | `B8DM32NIB8J4ND8DNBNTIBIE` | 紧邻已知自定义事件大小计算入口 `0x0064BE7D`；可以确认它处在事件大小/队列处理区域，但不能证明它是否属于同一个自定义协议。 |
| 153 | `0x004FA35D` | 0 | `L48XN65KU0NYTS523HY8GJEDY63KH` | 注册记录的覆盖长度为 0。这不是正常的可解释 Hook 长度，可能是占位记录、私有加载器标记或构建工具产生的特殊项；不能按普通代码注入解释。 |
| 154 | `0x004C6CF8` | 6 | `KD873HWYFB7DN36G67DUY4BGT32GD` | 该函数在 `0x004C6CF8`、`0x004C6D55`、`0x004C74D3`、`0x004C7861`、`0x004C76C4`、`0x004C7194`、`0x004C6EDA`、`0x004C6F1A`、`0x004C6DB2`、`0x004C71D2` 共 10 个位置复用。它们集中在游戏的事件/网络处理区域，明显是一个跨多个分支的统一定制处理，但公开资料没有函数体。 |
| 155 | `0x004C6D55` | 6 | `KD873HWYFB7DN36G67DUY4BGT32GD` | 同上，第二个分支入口。 |
| 156 | `0x004C74D3` | 6 | `KD873HWYFB7DN36G67DUY4BGT32GD` | 同上，第三个分支入口。 |
| 157 | `0x004C7861` | 6 | `KD873HWYFB7DN36G67DUY4BGT32GD` | 同上，第四个分支入口。 |
| 158 | `0x004C76C4` | 6 | `KD873HWYFB7DN36G67DUY4BGT32GD` | 同上，第五个分支入口。 |
| 159 | `0x004C7194` | 6 | `KD873HWYFB7DN36G67DUY4BGT32GD` | 同上，第六个分支入口。 |
| 160 | `0x004C6EDA` | 6 | `KD873HWYFB7DN36G67DUY4BGT32GD` | 同上，第七个分支入口。 |
| 161 | `0x004C6F1A` | 6 | `KD873HWYFB7DN36G67DUY4BGT32GD` | 同上，第八个分支入口。 |
| 162 | `0x004C6DB2` | 6 | `KD873HWYFB7DN36G67DUY4BGT32GD` | 同上，第九个分支入口。 |
| 163 | `0x004C71D2` | 5 | `KD873HWYFB7DN36G67DUY4BGT32GD` | 同上，第十个分支入口；覆盖长度比前九处少 1 字节。 |
| 164 | `0x004C782B` | 6 | `B63N75N698FNE63JF87EN` | 与上述十个事件/网络区域入口相邻，可能是同一私有协议的收尾或另一分支，但没有公开实现可验证。 |

> **重要限制**：表中“无法确认”不是说这些 Hook 一定危险或一定无用，而是现有 DLL 没有源代码/PDB 函数体。要继续确认，需要同版本 `gamemd.exe`、反汇编器、运行时断点和对比测试。不要根据随机名称自行删除这些项，否则可能破坏联机协议或存档流程。

## 12. 与维修功能的关系

上一次生成 D 版时，明确从 Hook 注册表中移除了 4 条维修相关记录：

| 被移除的注入点 | 原处理函数 | 原作用 |
|---:|---|---|
| `0x00700594` | `TechnoClass_WhatAction__AllowAlliesRepair` | 允许单位在盟友维修厂/维修站维修。 |
| `0x00740006` | `UnitClass_WhatAction__AllowRepairFlyMZone_Prefix` | 维修判定前暂时把飞行单位的移动区域改成普通区域。 |
| `0x0074012A` | `UnitClass_WhatAction__AllowRepairFlyMZone_Prefix` | 同一飞行单位维修兼容逻辑的第二个入口。 |
| `0x007401C1` | `UnitClass_WhatAction__AllowRepairFlyMZone_Suffix` | 维修判定后把飞行单位移动区域恢复为飞行。 |

所以 D 版并不是“删除游戏原生所有维修”，而是取消 Spawner/RA2 模式额外放宽的维修行为。游戏本身的维修厂、工程师、维修任务等原生代码仍然存在。

## 13. 注入点和兼容性风险

1. 这些地址针对特定的 `gamemd.exe` 构建。地址相同不代表对 `gamemd_359.exe`、`gamemd_357_jump.exe` 或其他补丁版本都安全。
2. `0x006BD7CB`、`0x0055DDA0/0x0055DDA5`、`0x0067E6DA` 等位置存在多个 Hook 叠加或别名。删除其中一个记录可能影响其他记录的返回路径。
3. 覆盖长度必须覆盖完整机器指令。不能手工把地址改成“看起来相邻”的位置，也不能把长度改为 5 以外的值来试错。
4. `.syhks00` 记录的目标地址是游戏 VA；DLL 的 `0x10000000` 映像基址只用于解析导出函数指针，二者不要混淆。
5. 观察者、聊天、Protocol Zero 和统计功能都受配置开关影响。Hook 被安装不代表每一局都会执行功能分支。
6. 静态分析可以确认“哪个入口被接管”和“源码函数做什么”，但不能替代实际联机、读档、随机地图和多分辨率测试。

## 14. 复核方法

要复核本文是否仍对应当前文件，可执行以下只读检查：

```powershell
Get-FileHash -Algorithm SHA256 .\CnCNet-Spawner_D.ddll
```

并确认结果为：

```text
0f47643aaaaf8a8ee50a47fe16a75e0b302671f89010a0319c4db0c88ceae4b5
```

如果 DLL 被重新编译、替换或重新排列 Hook 表，应重新生成地址清单；尤其要重新核对最后 15 条混淆记录，本文对它们的保守说明不能自动适用于其他版本。
