# 引擎补丁实施计划与证据

四项任务均未完成验收。最终功能放在 launcher_lib/core/patch；原型、测试及研究辅助文件放在 tests/np2。运行时不得依赖 Ares/small_Ares 临时文件。原生引擎 SYNC 文件不由启动器生成或替换。

## 执行顺序

1. INI 自动装载：迁移 x86 构造器，验证生产完成调用仅执行一次、读取 INI 的栈参数、乘员创建和加入流程；校验 PE、原生入口与完整 payload；验证与 fix_rng 两种组合顺序、重复安装、损坏拒绝后源文件不变。最后在隔离游戏副本验证玩家/AI 生产及读档。
2. 动画/辐射归属：核对动画创建、子动画传播、DamageArea/ReceiveDamage 和销毁路径。保存施放单位及所属玩家，处理死亡、地址复用和存档指针重映射，再交给原生击杀及经验流程。现有 direct_kill_hook 仅记录事件，不能修复上游归属。
3. 反隐身：对比用户提供的 gamemd_反隐身.exe 与匹配基线，记录差异及反汇编；跟踪探测器移动、死亡、装载和换所属时的格子状态。先验证残留探测范围假设，再做最小补丁，测试存活探测器及友军关系。
4. AI 机场 RE：分析满载机场受击/销毁、飞机解链、任务切换、目标选择、随机数调用和对象释放；核对 NPSE 二进制及 Ares/Phobos 实现。找到确定缺陷后做最小修复，并以相同地图/种子双端验证。探索结论必须区分候选缺陷与已证明的 RE 根因。

## 2026-09-26 证据

- INI 安装检测已由字符串标记改为完整 payload 比对，要求 Hook 精确指向节起点。安装增加四个原生函数入口签名、镜像基址/对齐、已有同名节和 overlay 检查，并重算 checksum、替换前校验临时文件。
- 真实 EXE 副本写入测试尚未运行成功：conda/waw2 在系统临时目录与工作区新建目录内写 test.exe 均返回 PermissionError。不是功能测试通过，也不能据此判断补丁兼容性。
- Phobos/Phobos/src/Misc/Hooks.BugFixes.cpp 的 TechnoClass_ReceiveCommand_RequestUntether（0x6F4BB3）说明多停机位机场首架飞机解链后，其余飞机可能残留 IsTether。该实现通过检查剩余 RadioLinks 保留机场 tether 状态。当前仅为相关候选，未证明其引发 RE。
- Phobos/Phobos/src/Ext/Aircraft/Hooks.cpp 的 BuildingClass_ReceiveDamage_NoDestroyLink（0x4425B6）属于可配置的紧急起飞行为；不能直接当成同步修复移植。

每项最终交付记录原始字节、Hook/返回地址、ABI、字段偏移、输入输出哈希、兼容范围、测试命令和行为结果。编译成功、注册成功均不能代替实测。

## 旧反隐身 EXE 差异核查

用 `conda run -n waw2 python -B tests/np2/inspect_engine.py gamemd_359.exe <旧文件路径>` 可重复核查。

- 当前 359 SHA256：`e438cd602f7ad03ea1bec4be9b9ae057766d14d168a6f69e869caed30b5dbf41`。
- 旧反隐身 EXE SHA256：`34d9c064104940672d5a9d15005a41c6f07d93ce46afdf811815340f388720fa`。
- 两文件均为 5562368 字节，共 9 段差异、202 个不同字节。两处文本从 359 变为 357，意味着这不是已证明匹配版本的单功能差分，不能直接把所有差异打包为修复。
- 旧文件的 0x709218 是 `mov al,[ecx+0x157b]`；359 在这里跳到 0xC347B0，先检查 `[esi+0x660]` 并可能直接返回，再执行同一条读取。该额外字段尚未确认语义，不把它称为反隐修复。
- 0xC2C7D2 的分支在旧文件指向 0xC29960，359 指向 0xC347D0。对应处理逻辑位于伤害流程；359 额外调用 0x489180。YRpp/MapClass.h 将该函数标为 GetTotalDamage，用于按装甲计算伤害。故此差异也包含伤害计算行为，不能作为探测器格子清理修复直接移植。
- 添加探测、移动更新、Limbo 和换所属的四个 Phobos Hook 位置，在这两个二进制中指令相同。尚无证据表明旧文件修正了这些路径。
- Phobos 的实际 Sensors 修复记录 LastSensorsMapCoords，并在上述清理路径使用记录位置；还涉及跳跃喷气坠毁及字段存档。这提供实现研究方向，但不是对当前 NPSE 根因的最终证明。

## 原生调用核对：动画伤害与探测范围

上述 359 哈希的反汇编确认动画 AI 在 0x424604 执行 `push 0`（SourceHouse），0x424606 执行 `push 1`（AffectsTiberium），0x42463A 压入弹头，0x42463B 执行 `push 0`（SourceObject）。0x424640 获取坐标后，ECX 为坐标、EDX 为伤害，0x424647 调用 0x489280。YRpp/MapClass.h 声明该函数为 fastcall DamageArea。这证明这一动画伤害路径确实没有向原生伤害逻辑提供施放者和玩家。

接下来的归属实现必须覆盖创建/传播/销毁与存档；不能随意使用 AnimClass::OwnerObject，因为它可能是附着对象或受害者，也不能只把显示用 Owner 当成单位施放者。辐射场 RadSiteClass 的原生布局没有施放者字段，需要独立处理创建及伤害应用路径。Phobos 参考入口为 BulletClass_Detonate_ApplyRadiation 0x469150，部署辐射相关入口为 0x5213B4；尚未核验当前 NPSE 对这些入口的改写。

探测器 RemoveSensorsAt（0x4DE940）收到 CellStruct::Empty 时，在 0x4DE98C 起重新获取当前坐标。其格子循环在 0x4DEA38 先调用 0x4870D0 检查对应玩家计数是否大于零，0x4DEA3F 在不满足时跳过；满足后才在 0x4DEA48 调用 0x487160 递减。因此当前这条调用链不能用“无条件从零递减造成下溢”解释。移动时使用 LastMapCoords、Limbo 时使用重新取得的当前格子，仍需验证与实际登记位置不同的触发路径。

可重复读取：`conda run -n waw2 python -B tests/np2/inspect_engine.py gamemd_359.exe --va 0x424538 --size 0x114`；探测循环使用 `--va 0x4DE940 --size 0x180`。反汇编必须从指令边界开始，任意地址解码出的指令不能作为证据。

## 动画归属生命周期入口

`verify_animation_sites.py` 在上述 359 镜像验证了七处指令片段，以及动画构造和伤害函数的两个 call 目标。该脚本只读，不代表补丁已经实现。

弹头伤害动画在 0x469C93 调用 0x421EA0；0x469C98 起检查返回值，成功路径跳至 0x469D06。创建上下文中 ESI 是 BulletClass，后续原生代码在 0x469CAF 读取 `[esi+0xB0]` 获取施放单位。可在构造返回后保存施放者，但必须保留返回值及原分支行为。失败分支 0x469C9C 已被 NPSE 跳到 0xBA0798，不可覆盖为原版代码。

动画构造尾部候选 0x4226F6 和析构候选 0x422967 的六字节原始指令已核验；拖尾动画在 0x4242E1 分配 0x1C8 字节，需继承父动画归属。Phobos 在 Anim/Body.cpp 将 +0xD0 改作扩展指针，但同时修改两处初始化和 0x42543A 的原用途。因此不能仅存指针到 D0；还需验证 NPSE 的所有该字段引用、加载/保存及指针失效流程。新局成功不足以证明存档和施放者死亡后的安全性。

### D0 的原用途已确认：CRC

0x425410 起的函数在 0x42543A 读取 `[esi+0xD0]`，0x425443 调用 0x4A1D50。Phobos/YRpp/CRC.h 将后者声明为 CRCEngine::operator()(int)。这不是存档写入；是把原始整数加入 CRC。`verify_animation_sites.py` 已将完整 14 字节片段和调用目标加入校验，当前 359 通过。

因此若借用 D0 存储进程局部扩展指针，必须避免把其地址加入联机 CRC，同时考虑如何让有游戏意义的归属状态以稳定标识参与一致性检查；不能直接移植一个指针写入 Hook。Phobos 的 0x42543A → 0x425448 跳转正是跳过此段，不能误读为跳过序列化。该发现只约束新补丁实现，并非当前 AI 机场 RE 根因证据。

Phobos 中施放者指针失效从 TechnoExt 析构出发，AnimRefCount 非零时扫描 AnimClass::Array，清空匹配的 Invoker；InvokerHouse 单独保存。静态补丁也需要等价的失效行为，且存档仍需另行核验。

### 存档入口和稳定 ID 方案核查

当前镜像动画构造函数 0x42201C 写入主虚表 0x7E3354；虚表槽 5、6、13 分别指向 Load 0x425280、Save 0x4253B0、CRC 0x425410。核验脚本已检查三槽和读写入口。

Load 在 0x42528C 调用 ObjectClass 基类加载，之后重建虚表并为 +0xC8、+0xCC、+0x17C、+0x180 调用 0x6CF240（管理器 0xB0C110）进行指针重映射。没有为 D0 注册重映射。Save 在 0x4253FA 委托 0x410320；后者取得虚函数 Size 返回值后，将整个对象字节写入 IStream。因此 D0 会随原始对象保存，但若其中存储地址，加载后不会自动变为新的施放者地址。

下一步评估在 D0 保存施放者 UniqueID：该整数可参与 CRC 和原始对象存档，避免扩展地址问题。仍须证明 D0 所有用途兼容、UniqueID 在读档后保持、对象销毁后索引移除、查找结果类型正确，以及无法找到施放者时仍保留玩家归属。YRpp 提供 AbstractClass::TargetIndex（0xB0E840）布局，但其 ID 语义尚未核验，不能直接假定该索引按 UniqueID 查找。

### 步兵 TargetIndex 的键和值已核验

0x410220 的 Fetch_ID 从接口指针 +0xC 读取整数；步兵构造在 0x517BCA 传入对象 +4，因此读取实际对象 +0x10 的 UniqueID。0x517BCE 返回值保存在栈 +0x14，0x517C88 取出并写入 TargetIndex 节点的键，0x517C9B 将 ESI 对象地址写入节点 +4。表指针/计数为 0xB0E840/0xB0E844，节点跨度八字节。

步兵析构在 0x517EC3 获取相同 ID，查找后在 0x517F3B 起搬移后续节点，0x517F62 减少全局计数并清空末节点。场景 ID 生成函数 0x68BCB0 递增 Scenario +0x214。五处相关指令已加入只读核验并在当前 359 通过。

这些证据支持“存 UniqueID、运行时解析、找不到时不给已死亡单位授予经验”的方案，但目前仅证明步兵构造/析构。车辆、飞机、建筑、读档索引重建和 D0 全部用途仍待核对，不可据此声称全单位支持。

### 归属查询原生子程序

`attribution_payload.build_resolve_invoker` 已生成 147 字节 x86 子程序：EAX 输入 ID，EAX 返回当前索引中的 Techno 指针或零，保存其他通用寄存器及 EFLAGS。逐个扫描八字节索引项、复核对象 +0x10 的 ID，再经虚表 +0x2C 的 WhatAmI 过滤 Unit/Aircraft/Building/Infantry。该代码只供模拟线程调用，不缓存对象地址、不改索引排序/缓存。

Capstone 完整解码 147/147 字节，并确认分支落点、保存 EAX 的 pushad 栈偏移和恢复路径。尚未通过执行级测试，也未接入伤害 Hook 或注册为可用功能。下一步需执行测试空表、未命中、销毁移除、ID 不匹配、非 Techno、四类有效对象和寄存器/栈平衡；之后才接入创建/继承/伤害路径。完整任务仍包括辐射、反隐和机场 RE。

### 读档重建和伤害调用桥接

步兵 Load 0x521960 在读取前调用 Fetch_ID，删除旧索引；0x5219EE 调用 FootClass 加载；随后 0x521A5A 再取 ID，0x521A93 写键、0x521AA1 写对象地址。这证明步兵读档后索引使用加载后的 ID。另在飞机 0x413E89、建筑 0x43BBD5、车辆 0x735695 找到创建时 Fetch_ID 后访问 TargetIndex 的路径，其他类型的完整加载/删除链尚需补齐。

`build_animation_damage_bridge` 生成替换 0x424647 CALL 目标的代码，保存现场后对正数 D0 解析施放者，改写原调用栈 SourceObject 和 SourceHouse，再恢复现场并尾跳原生 DamageArea。pushfd/pushad 共 36 字节，因此两个参数写入当前 ESP+0x28/+0x34。伤害量、坐标、弹头、AffectsTiberium 与返回地址保持原调用传入值。

桥接有严格前提：D0 是归属写入逻辑设置的 ID，+0x180 是保存的施放者玩家；自然动画 D0 必须为 -1。归属写入、继承和字段兼容性尚未全部完成，故桥接未安装、未注册。已完整反汇编检查，尚未执行级验证。不能将该桥接单独打进 EXE。

### 创建桥接与实际 x86 执行测试

`attribution_payload.py` 新增撞击动画和拖尾动画创建桥接原型。用 JMP 替换构造 CALL，桥接内部 CALL 原构造函数，再保存其返回现场；撞击路径从 Bullet+0xB0 取施放单位 ID/玩家，拖尾继承父动画记录。原构造函数 0x42270F 的 `ret 0x1c` 已确认其消费七个栈参数。空返回、无施放者及无归属父动画不写入字段。返回到原来的 0x469C98/0x424322，不覆盖 NPSE 在 0x469C9C 的分支。

通过 `conda run -n waw2 python -B tests/np2/test_attribution_native.py` 执行测试。Python 使用 waw2，测试夹具在独立 SysWOW64 PowerShell 进程中实际运行生成的 x86 指令。由于 CLR 占用部分低地址，仅将测试机器码中的引擎绝对地址及相对调用/跳转目标统一映射到 +0x30000000；正式原型地址不改。引擎对象、构造函数、WhatAmI 和 DamageArea 均为夹具，未执行游戏 EXE。

覆盖四类 Techno、非 Techno、空表、空地址、缺失 ID、对象地址复用/ID 不符、多节点命中与未命中；撞击/拖尾构造成功失败、七参数及 this 传递、构造仅调用一次；有无归属、施放者存在/已从索引删除的伤害调用。检查通用寄存器、EFLAGS、栈平衡及四个伤害参数。该执行验证取代此前“仅完整反汇编”的状态，但不证明字段复用、真实对象生命周期、新局读档或游戏得分经验正确。

尚未解决的集成风险：Anim+0x180 参与原生调色/所属逻辑，D0 在 NPSE 全部路径的用途仍未穷尽；所有原型继续留在 tests/np2，不能注册为正式 patch。辐射场、反隐和 AI 机场任务仍未完成。

### NPSE 辐射路径核验

`verify_radiation_sites.py gamemd_359.exe` 已核对 14 处完整指令片段及 RadSite 的 Load/Save/Size/CRC 虚表槽。NPSE 的对象大小为 0x78，原版字段到 +0x70；额外 +0x74 在 0xB95005 从 Bullet+0x130（武器类型）写入。0xB9324C 使用该指针的 +0x174 伤害系数及 +0x190 弹头，0xB9684E 对 +0x74 注册读档重映射。不能把 +0x74 当空闲字段，也不能覆盖回原版辐射伤害逻辑。

当前 0xB94CE2 从 Cell+0x14C 选取辐射场；0x4DA629 调用 ReceiveDamage 前仍以零传入施放者和玩家。辐射归属需要在 NPSE 已有选场/伤害链上添加，保留原来的系数、弹头、免疫及计算时机。重叠辐射和同格追加辐射的归属策略仍须明确及验证。

辐射构造直接调用的三个候选，经周边指令核验分别位于弹头引爆 0x4691C3、旧辅助函数 0x46AE0E、COM 类工厂 0x6C134C；对应分配大小位于 0x4691B3、0x46ADFE、0x6C133C，均为 0x78。`engine_xrefs.py` 仅生成直接 call/jmp 字节候选，不能排除间接调用或把候选当作自动证明。

重要存档限制：0x410380 原生 Load 首先读四字节旧对象地址，然后在 0x4103C7 调用当前对象的虚函数 Size，将该长度直接用于 IStream::Read。并非从存档读取对象长度。因此直接扩大 RadSite::Size 会使旧存档读取错位，不能仅修改三个分配大小及 Size 就安装。原有 CRC 0x65B3B0 只委托 AbstractClass；新增有游戏意义的归属状态也需要纳入确定性校验。

### INI 安装及原生执行验证更新

此前“工作区内无法写入测试副本”的限制已经重新验证：在现有 tests/np2 下写入临时 .bin 文件成功。`test_ini_installer.py` 使用真实 359 镜像的临时副本，原始 gamemd_359.exe 不变。5 项 unittest 通过，覆盖安装和完整 payload 检测、重复安装不变、安装后 PE checksum、原文件允许修改范围、patch_list 关闭/启用、与 fix_rng 两种顺序组合、11 类损坏输入拒绝且文件不变、payload 损坏拒绝、模拟原子替换失败后的源文件及临时文件清理。组合测试证明两个补丁都可检测，不声称旧 fix_rng 安装器会重算最终 checksum；测试时它还报告了既有未关闭读取句柄的 ResourceWarning。

正式 INI 安装器新增 PE/可选头边界、x86 架构、节表和对齐、原始/虚拟节范围与重叠、完整签名读取边界、全零新节头空间检查。检测也检查版本、原生函数签名及节属性。写入采用同目录独立临时文件，复核成功后原子替换，避免固定临时文件名冲突。

`test_ini_native.py` 用实际生产 payload 在隔离 x86 进程通过 8 组测试：关闭与错误真值、大小写及空白、空 token/未知类型、四种启用真值、空乘员列表、敞篷通知、32 人上限、创建失败。检查 CompletedProduction 首先且仅调用一次、ReadString 的 this/section、创建 Owner、设置位置、Remove、AddPassenger 参数/次数和 Transporter 写入，以及生产调用返回状态的寄存器/EFLAGS/栈恢复。夹具重复使用一个模拟乘员对象；这些测试不证明真实地图对象生命周期或读档行为。

可重复命令：

```
conda run -n waw2 python -B tests/np2/test_ini_installer.py
conda run -n waw2 python -B tests/np2/test_ini_native.py
conda run -n waw2 python -B tests/np2/test_attribution_native.py
conda run -n waw2 python -B tests/np2/verify_radiation_sites.py gamemd_359.exe
```

INI 的游戏中新局/读档、玩家/AI 实测仍未完成；四项总目标保持未完成状态。

### 机场解链：已用实际引擎指令复现的缺陷

`test_airport_native.py` 从 SHA256 为上述 359 的镜像提取并执行 TechnoClass::ReceiveCommand（0x6F4AB0）、RadioClass::ReceiveCommand（0x65A820）、SendCommandWithData（0x65A970）、SendCommand（0x65AAA0）、ObjectClass::ReceiveCommand（0x5F5320）及 Techno 转型函数（0x40DD70）。跳转表也取自镜像。仅按统一地址偏移调整绝对引用；真实收发、递归互发及 RadioLinks 删除指令未被 Python 模拟逻辑替代。对象和虚表仍为测试夹具。

原始引擎在 NotifyUnlink（命令 3）中先要求双方 IsTether（0x6F4C50/+0x418），才发送 RequestUntether（25）。RequestUntether 在 0x6F4BA6 清除当前对象 IsTether，然后通知另一端。机场有四个 tether 连接时，首架释放后机场标志变为 false；剩余飞机释放时跳过 Untether，导致其 RadioLinks 已删除但 IsTether 仍为 true。飞机和机场主动发出 NotifyUnlink 都能在此原生收发链复现。RadioLinks 的 Items/Capacity 偏移 +0xE4/+0xE8 已由 0x65A854–0x65A870 等原生访问核对。

`airport_untether_payload.py` 原型在 0x6F4BB3 原生互发完成后扫描仍 tether 的其他连接，必要时恢复当前对象标志，保存现场并重放七字节 `pop edi; pop esi; mov eax,1`，跳回 0x6F4BBA。没有申请堆内存、新增对象字段或改变存档格式。

测试发现不能照搬“扫描全部连接”的版本：机场直接发送命令 25 时，当前发送者尚在 RadioLinks 中，互发返回过程可能把刚释放的飞机重新置为 tether。命令 `conda run -n waw2 python -B tests/np2/test_airport_native.py scan_all` 会在四连接、机场主动命令 25 的首架结果失败（实际标志 1，要求 0）。因此当前候选排除正在释放的发送者。Hook 原始栈 sender=ESP+0x1C；pushfd/pushad 后从 ESP+0x40 读取。

默认命令 `conda run -n waw2 python -B tests/np2/test_airport_native.py` 通过 16 组实际 x86 测试：原始/排除发送者候选 × 1/4 个连接 × 两个发起方向 × 命令 3/25。原始组确认缺陷结果；候选组要求每次释放的飞机标志归零，机场在还有其他 tether 连接时保留标志，最后释放后归零。命令 3 检查双方链接已移除，命令 25 检查链接保留；并检查非易失寄存器与栈平衡。

严格边界：这证明的是原生 Techno/Radio 收发链的状态缺陷，未证明用户报告的 RE。真实 Aircraft/Building 虚表 ReceiveCommand 分别是 0x4190B0/0x43C2D0，飞机还经过 Foot 0x4D8FB0；夹具尚未执行这些派生类逻辑或完整机场受击/销毁事件。命令 25 的派生类分派已静态核对会委托基础链，仍需完整行为验证。相同初始状态下该残留本身是确定性的，不能仅凭它断言会让两个客户端产生差异。

机场销毁还有 NPSE 特有分支：0x442586 跳至 0xC33D90，先比较建筑首个乘员与当前链接对象，再保留原有距离/建筑类型分支决定通知离开或直接伤害。另在 0x4422F9 开始收集 RadioLinks 到局部列表，0x442425 调用 Techno::ReceiveDamage，之后才于 0x44251F 遍历保存的对象。需要继续核对损伤回调期间链接对象的销毁/失效处理；目前没有把这个待核查路径认定为悬空指针根因。该候选仍在 tests/np2，未注册为“RE 修复”。

### 机场对象生命周期：排除过早的释放推断，修正归属查询

继续追踪确认 Techno::ReceiveDamage 可在 0x70266D 调用 FireDeathWeapon（0x70D690），后者在 0x70D782 同步引爆 Bullet（0x4690B0）。但不能据此认为所有受影响飞机立即释放内存。Aircraft::ReceiveDamage 的原生入口为 0x4165C0；无法进入坠毁时经虚表 +0xF8 调用 Foot::UnInit 0x4DE5D0，再进入 Object::UnInit 0x5F65F0。

Object::UnInit 在 0x5F6616 广播失效，0x5F661F 调用 Limbo，0x5F6625 将 IsAlive（+0x90）清零，然后把对象加入 0xB0F698 的回收数组（Items=0xB0F69C，Count=0xB0F6A8）。后续 0x725C70 检查对象是否死亡，删除队列里的所有相同地址项，再调用 Release/必要时析构。扫描到的该回收函数直接调用主要在清场和游戏循环边界，包括 0x55DE9F；目前没有证据表明此机场受击链必然在返回前回收保存的飞机。

`test_deferred_delete_native.py` 实际执行镜像的 Object::UnInit、IsDead 和回收循环指令；失效广播、Limbo、KillPassengers、Release 为可观察夹具。3 组测试通过：调用 UnInit 1/2/4 次后，回收前 IsAlive=0、对象进入列表、Release 次数为零；显式运行回收后列表清空且 Release 只调用一次。该测试证明所测路径的延后回收及重复项处理，不证明任意死亡回调都不会触发别的回收路径。暂不添加以“必然已释放”为前提的机场补丁。

这修正了动画原型中的实际遗漏：TargetIndex 在析构前可能仍包含已 UnInit 的单位。查询原型原先只检查 ID 和 RTTI，不能称为 live 查询。现在在确认四类 Techno 后再检查 +0x90 非零和 Health（+0x6C）>0；其他 Abstract 类型不会被越界读取这些字段。新增已死亡但仍索引、零/负生命值测试，以及完整伤害桥接测试：待回收施放者返回 null，但已保存的 SourceHouse 仍传入。归属执行测试总计 29 组，仍不等于字段兼容性或游戏验收。

### 旧“反隐身”镜像差异的进一步解释

Phobos/YRpp/TechnoClass.h 将 0x7091D0 明确命名为 CanPassiveAcquireTargets；BuildingClass.h 中 unknown_65C 后的字节字段是 HasPower，即 +0x660。当前镜像 0xC347B0 的分支是在建筑不能供电时阻止被动索敌，而不是探测器格子注销。旧镜像缺少这个分支，不应作为“狗死后清除反隐格子”的功能拷贝。该证据加强了此前的结论：必须针对 Sensors 登记/移除路径实现和验证，旧文件名不能证明修复内容。

### 动画 Owner 复用方案被原生执行反例否定

新增 `audit_animation_fields.py`：只读搜索可执行节中指定 displacement 的逐字节解码候选，不把候选当作指令边界或对象类型证明。动画原生范围 0x421EA0–0x425550 的 D0 候选为两处构造初始化和 CRC；NPSE 0xB90000–0xC40000 的两个 D0 候选位于 0xC2A906、0xC3290C，分别涉及类型扩展读取及另一个扩展构造，不能单凭偏移认作 Anim。该搜索不能排除字段别名、间接访问或其他范围。

确认的严重冲突：MakeInfantry 路径 0x424988 读取 Anim+0x180，0x424992 检查 House+0x1F5（Defeated）；空 Owner 或已战败时遍历 House 数组，0x4249D8 将匹配的替代 House 写回 Anim+0x180。因此先前将它称为“保存的施放者玩家”不成立，不能将现有创建/伤害桥接直接安装。动画所属的其他语义还包括调色和生成单位所属，修改它也可能改变这些行为。

`conda run -n waw2 python -B tests/np2/test_animation_owner_native.py` 通过 3 个实际 x86 用例：存活所属保持、战败所属被替换、空所属被填入。执行的是 359 原始 0x424988–0x4249EC 指令，House 类型查找为返回固定 ID 的夹具；仅验证所属选择，不创建步兵、不代表游戏验收。旧归属原型顶部已明确标记此已证实的不正确存储契约。

后续方案需将 SourceHouse 与动画 Owner 分离。候选 Anim+0x124 在 Ares 头文件为 unknown_124、Phobos 为 padding_121 的后四字节；动画原生范围内搜索到的 +0x124 均为虚表调用槽，并非字段读取。但这还不是空闲字段的完整证明，不能立即写入。若采用该字段存玩家稳定索引，需要核实全镜像访问、House 数组读档稳定性、旧动画默认状态门控，并将新归属状态加入 CRC；不要在未核验时改为存裸指针。四项总体任务仍未完成。

### 独立来源玩家索引及 CRC 原型

已替换 tests/np2 中旧的 Owner 复用原型。创建桥接现在把来源 House+0x30 的 ArrayIndex 存入候选 Anim+0x124；无 House 时存 -1；拖尾继承该索引。Anim+0x180 完全保留构造结果。伤害桥接通过新 `build_resolve_house` 从 House 数组解析索引，检查非负、Count 上界、Items/slot 非空及对象 ArrayIndex 匹配。House 的 Defeated 不作为拒绝条件：战败玩家仍是原始来源。未找到单位时仍可保留来源玩家，未找到玩家时返回 null，不采用动画 Owner 作为替代。

House 构造 0x4F54B8 初始化 ArrayIndex=-1，0x4F6008 从 House::Array.Count（0xA80238）取值，0x4F6010 写入对象 +0x30。数组 Items 是 0xA8022C。注意 0x510ED0 的 FindByIndex 在当前 NPSE 解释 PlayerAt 选择器，不可拿它直接解析 ArrayIndex。House 虚表 0x7EA8A0 的 Load=0x503040、Save=0x504080；Load 入口另有 NPSE 跳转 0xB9C73E，完整读档核验仍待继续。

`test_attribution_native.py` 现在通过 40 个 x86 用例，新增独立来源索引、无 House、战败 House、负索引、越界、空表、空槽、对象索引不匹配，检查创建桥接不改变 Owner。`test_animation_owner_native.py` 扩展为 5 例，其中两例串接原生 Owner 选择和新伤害桥接；原单位已从索引消失，玩家战败造成 Owner 被替换后，伤害仍归原记录 House。这比单独喂入固定字段的测试多覆盖了实际发现的冲突路径。

新增 `build_animation_crc_bridge`：以 JMP 替换 0x425443 的原始 CALL，内部先且仅执行原来的 D0 CRC 调用，再在 D0>0 时追加 +0x124 的玩家索引；保存并恢复原调用结果的寄存器/标志，跳回 0x425448。D0<=0 时绝不读取/校验候选 padding，避免旧动画未初始化字节参与同步。

`conda run -n waw2 python -B tests/np2/test_animation_crc_native.py` 通过 7 例。执行 359 原始 0x4A1D50 和 0x4A1DE0 的 CRC 指令及原查表数据，结果与 Python zlib 独立计算一致；覆盖无归属 padding 不同、来源 House 不同、Owner 不同、缺失 House。检查 CRC 缓冲无残留字节、栈平衡、非易失寄存器和原始调用 EAX。未执行整个动画 CRC 虚函数，也未证明联机游戏同步。

扫描器已修正：不再排除 EBP，因为引擎可把对象指针放入 EBP。重新搜索候选 0x124 后，动画原生范围仍为 5 个虚表槽调用；NPSE 范围增至 15 个候选，多出的 0xB971AB/0xB971BF/0xB97939/0xB97B93/0xB97E31 需跟踪对象类型。全原生代码范围候选还涉及许多非动画对象，不能仅凭“头文件 padding”宣布兼容。当前字段方案、House 完整存档生命周期、创建覆盖范围仍未验收，故全部留在 tests/np2，未注册生产功能。

### 原生存档记录和 Next 转换验证

`test_attribution_save_native.py` 通过 4 例，执行原生 Abstract Save 0x410320–0x410377、Load 0x410380–0x4103DA。内存 IStream 为读写夹具；虚函数 Size 返回当前动画大小 0x1C8；指针重映射登记为参数记录夹具。验证源对象写出的记录长度恰为 4+0x1C8，加载到不同地址后 D0/124 保持，Owner 保持原始字节（未进行 swizzle），当前引用计数保留、旧/新对象地址正确登记、返回值/非易失寄存器/栈正确。这证明标量字段无需扩大对象记录；不证明完整动画 Load、House 重建或游戏读档。

House Load 在 0x5031C9 调用原始 Load 0x410380，随后 0x5031E1 调用加载用构造 0x4F5190。对其线性解码没有发现直接 +0x30 字段写入；仍需验证数组顺序及完整扩展路径。NPSE Load 前置 0xB9C73E 清理 +0x16118 向量，跳 0x7E05C1 清理 +0x160E8 向量，再经 0xC2A280 回原流程；这些扩展不能被略过后宣称完整兼容。

对上一轮 EBP 候选的进一步定性：0x6CEA20 的 INI 读取入口在 0x6CEA2F 将 this 存入 EBP，0x6CED28 跳入 0xB97080，然后到 0xB971AB/0xB971BF。0xBA39B8 字符串为 Lighting，该分支调用 ReadBool(0x5295F0)；这是 SuperWeaponType 的扩展配置路径，而不是 AnimClass 运行对象。其余候选仍需按各自入口核验。

在现有 `tools/southern_cross/research/rulesmd.ini` 快照和 `artmd_fix.ini` 中找到了用户例子的具体关系。这两个文件尚未证明等于运行游戏时 MIX/覆盖 INI 的最终合并结果：

- MARINA 的 NewMarinaGun/Elite 武器通过 NewMarinaGunWH/EWH 的 AnimList 生成 MARINAEXP1/2/4/0；art 中对应 Damage=205/455/955/5，Warhead=MarinaDamageWH，并通过 Next 转入 RHINAPEXP/APOCEXPE/CRIVEXPN/PLEXP。
- `test_animation_next_native.py` 执行原始 0x4247F3–0x424925 的 Next 转换，3 例通过；类型指针被替换但 D0/124/180 保持，未构造新动画。只覆盖已加载 SHP 元数据、固定 Rate、非 Normalized 分支；在调用 Start 前捕获，不证明整个下一动画生命周期。
- CDK (Cherdenko) 的 CherdenkoFlare 使用 Airstrike=yes 弹头，AirstrikeTeamType/Elite 均为 CDKB。CDKB 为不可选择、Trainable=no 的代打飞机，Primary=CherdenkoATWeapon。因此即使补齐动画发射者指针，也不能立即声称查丹科本人获得经验；还需核验从飞机到 Airstrike::Owner 呼叫者的归属传递，及飞机退出后记录的有效性。
- Ares 的 Hooks.Veterancy.cpp 在 0x702E9D 另有 ExperienceFromAirstrike 逻辑。当前 359 此处是原生/NPSE 的运输乘员、Trainable、MissileSpawn 分支，不能直接套用 Ares 行为。完整 RegisterDestruction 前置路径仍待核对，尚未断言当前完全没有呼叫者转发。

新命令：`conda run -n waw2 python -B tests/np2/test_attribution_save_native.py`、`conda run -n waw2 python -B tests/np2/test_animation_next_native.py`。本轮未改生产 patch，也未改 mp_network.py。任务继续包括辐射、反隐和机场 RE。

### 空袭呼叫者归属原型

进一步核验：0x65E8EF 从调用参数取 Airstrike 对象，0x65E8F5 存入创建的飞机 +0x294。Airstrike 构造 0x41D3F8 从参数读取呼叫者，0x41D3FF 写入 +0x4C。Techno 的同一 +0x294 字段也用于被空袭目标和呼叫单位本身，不能对所有 Techno 都直接沿它查找呼叫者。

当前 RegisterDestruction 入口 0x702D40 从传入参数取得 EDI 击杀者；到 0x702E9D 前检查事件、计分资格、敌我关系和被杀单位等级，没有在这一段将飞机换为 Airstrike 呼叫者。后续 0x702FF5–0x703015 使用 EDI::Owner 累计得分。已检查路径支持在伤害动画创建时选择有效呼叫者；这仍不是对所有外层调用/NPSE 分支都不存在转发的全面证明。

`build_select_animation_source` 原型输入直接发射者，先经 WhatAmI 限定飞机（2），再读取 Airstrike+0x4C，通过既有 TargetIndex/ID/RTTI/IsAlive/Health 查询验证呼叫者仍有效且地址匹配，并要求两者当前 Owner 相同；符合时返回呼叫者，否则保留直接发射者。创建桥接增加可选 source_selector_va，用它记录呼叫者的稳定 ID 和 House 索引；不把 Airstrike/飞机裸地址写入动画。该原型要求读取时发射者及其 Airstrike 关联仍有效，尚未解决飞机在弹丸撞击前消失造成 Bullet::Owner 已清空的情况；可能需要将记录提前至发射/弹丸创建路径。

`conda run -n waw2 python -B tests/np2/test_airstrike_attribution_native.py` 通过 14 项原生 x86 夹具测试。覆盖有效呼叫者、普通飞机、空关联、已死/已从索引移除、易主、索引同 ID 不同地址、步兵/建筑/车辆不转发；串接构造桥接核对写入正确 ID，保留原构造返回寄存器/标志/七参数契约。另串接动画伤害桥接：创建后飞机退出，存活呼叫者仍传入；呼叫者也死亡时 SourceObject=null，SourceHouse 仍为原记录玩家。DamageArea 为参数记录夹具，不证明实际升级/得分或整个空袭生命周期。

原有 `test_attribution_native.py` 40 项回归仍通过。以上均在 tests/np2，未注册为正式补丁。下一步除已有字段/读档/辐射核验外，须覆盖弹丸发射到撞击前原单位消失的来源保存，避免只修复“飞机晚于撞击退出”的子情况。

### 辐射 ReceiveDamage 桥接原型及原生对照

新增 `radiation_payload.py`，候选入口为 0x4DA603（当前 JMP 0xB93248），此时 EDI 是 NPSE 选中的辐射场、ST0 是格子辐射量。来源 provider 的显式契约是 EAX=RadSite 输入，返回 EAX=单位 ID、EDX=House 索引，且保留其他寄存器和 x87 栈。provider 尚未实现；没有假设 0x78 大小的 RadSite 后存在可写空间，也没有覆盖已被武器指针占用的 +0x74。

桥接用现有 resolver 解析来源后，把结果放在本次调用的栈局部变量中，然后保留原 NPSE 的武器 +0x174 系数/+0x190 弹头或 Rules +0x1818 系数/+0x1834 弹头、x87 fmul 和原 0x7C5F00 转整数函数。调用原虚表 +0x16C ReceiveDamage 的七参数为：原伤害局部地址、距离 0、原弹头、施放者、IgnoreDefenses=false、PreventPassengerEscape=true、来源玩家。返回到 0x4DA62F。伤害指针仍指向原调用者局部，ReceiveDamage 修改伤害数值的行为保留。无 site 不调用 provider，不生成来源。

`conda run -n waw2 python -B tests/np2/test_radiation_native.py` 13 项通过：原 NPSE 提取代码和桥接分别运行武器专用/默认系数、无 site、level=1/137/500；另测来源单位从索引移除、死亡仍在索引、无归属。实际执行浮点乘法和原生转换函数/控制字，ReceiveDamage 是检查七参数并回写伤害的夹具。所有测试检查预期伤害、弹头、this、返回值、栈、非易失寄存器及原伤害局部写回。来源 provider 是测试替身，未声称保存/加载/叠加辐射或游戏得分验收完成。

下一步主线为 RadSite 来源持久化、同格合并归属和读档；查丹科仍保留为动画来源链必须覆盖的案例。当前仍未注册动画/辐射正式 patch。

### RadSite 合并行为核验

`test_radiation_merge_native.py` 通过 6 项原生 x86 用例，执行 0x65B530 `RadSite::Add`、NPSE 0xB93360 武器字段选择和原生 x87/整数换算。对于同一 RadSite 的追加辐射，原引擎先按 `RadLevel/LevelSteps` 计算当前强度，再把追加量加入并写回；武器存在时继续使用 `RadSite+0x74 -> Weapon+0x160` 的持续时间参数，缺失时使用 Rules+0x1804。该字段必须保留，不能用来存来源 ID。测试覆盖已有 level=100/25/0、追加 200、武器有无，检查 level、duration、weapon pointer、Activate/Deactivate 次数和 ABI。

这只说明“同一个 RadSite 追加”语义；尚未证明不同 RadSite 在同一 Cell 的合并顺序或最终 `Cell+0x14C` 选择。由于当前 0x78 对象没有确认的空闲持久字段，来源方案仍不能直接写入正式 RadSite；需要另一个同步/存档安全的映射，或扩大对象并兼容旧存档读取，二者均未完成。

### 反隐 Sensors 静态复核更新

新增 `verify_sensor_sites.py`，对当前 359 镜像 9 个入口做完整字节签名核验：登记 0x4DE839、移动 0x4D8606、Limbo 0x4DB36C、换家 0x4DBEE7、跳跃移动/坠毁 0x54C036/0x54D06F、移除入口 0x4DE940，以及计数检查/递减 0x4DEA38/0x4DEA48。命令 `conda run -n waw2 python -B tests/np2/verify_sensor_sites.py gamemd_359.exe` 全部 MATCH。

该证据确认 RemoveSensorsAt 的计数检查位于递减前；没有发现“死亡路径必然从 0 无条件递减”的静态事实。Phobos 的 LastSensorsMapCoords 记录方案仍可解释登记坐标和当前坐标不一致，但当前没有稳定的游戏复现或两端差异证据，不能据旧反隐镜像直接安装修复。反隐功能继续保持未实现状态。

### 机场派生类收发路径复核

新增 `verify_airport_derived_sites.py`，对 359 镜像核验 6 个入口：Aircraft 0x419143 的命令分派后在 0x419147 调用 Foot 0x4D8FB0；Building 0x43C300 后在 0x43C305 调用基础 Techno 收发 0x6F4AB0；基础 Techno、Radio 发送入口也匹配当前镜像。命令 `conda run -n waw2 python -B tests/np2/verify_airport_derived_sites.py gamemd_359.exe` 全部 MATCH。

这补强了先前 16 项 Radio 原生测试的适用范围：基础 `IsTether` 残留能通过 Aircraft/Building 的派生分派到达同一状态链。它仍未证明真实机场受击、乘员列表、死亡回调和两个客户端的同步差异；机场候选补丁继续只留在 tests/np2。
