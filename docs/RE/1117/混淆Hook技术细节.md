# CnCNet-Spawner-NP2.dll 混淆 Hook 逐项分析

分析日期：2026-11-17。只做静态分析与文档整理，没有修改或运行游戏二进制。

## 1. 范围与结论

当前 DLL 的 .syhks00 有 **164 条声明，其中随机大写字母数字命名的为 6 个函数、15 处挂接点**。分别负责：建筑类型快照、来源身份记录、事件 House 校验、单位控制权校验、炸弹引爆权限、生产许可。多数符合防伪造命令及防运行时篡改的用途，但缺少私有源码，作者设计意图属于推断。

另外存在动态补丁及完整性检查，不能把六个名称理解成整个 DLL 只有六项改动。下文对辅助函数说明已确认行为，也明确尚未追完的安装条件。

样本 SHA256：

    DLL a0c23ecf5d0f83d826153de7ed29d955b40b5a25a28fa52dcfa0580cc4404c9a
    EXE e438cd602f7ad03ea1bec4be9b9ae057766d14d168a6f69e869caed30b5dbf41

DLL 地址按首选基址 0x10000000 显示，实际可重定位。游戏地址与 DLL RVA 不可混用。本文“原逻辑”指当前 EXE 挂接点附近能够核实的引擎流程；当前 EXE 本身已有跳转补丁，例如 0x4C6DC5，不能冒充完全未修改的官方版本。

证据文件：[当前声明与导出清单](obfuscated_hooks_inventory.json)、[反汇编](obfuscated_hooks_disassembly.txt)、[此前初始化证据](spawner_init_binary_evidence.txt)。

## 2. 参数与返回值如何理解

Syringe 将挂接时寄存器保存为 REGISTERS，依据 Ares/YRpp/Syringe.h：

| 结构偏移 | 保存寄存器 |
|---|---|
| +0x08 / +0x0C | EDI / ESI |
| +0x10 / +0x14 | EBP / ESP |
| +0x18 / +0x1C | EBX / EDX |
| +0x20 / +0x24 | ECX / EAX |

以下伪代码 RESUME 表示 hook 返回 0，交还原流程；返回具体游戏地址表示重定向，不是普通业务返回值。覆盖指令的搬运、同址多个 hook 的衔接仍由注入器负责。

**纠正旧报告：生产检查从保存的 ECX 取 House，不是保存的 EDI。**DLL 内部再把它放到自己的 EDI，不能混淆两者。旧报告 spawner_protocol_factory_analysis.md 已更正。

## 3. 完整清单

| 名称 | 游戏挂接点 | 声明尺寸 | DLL RVA | 功能 |
|---|---|---:|---|---|
| FJ39YJD754G7EH458DH | 0x67E6DA | 6 | 0xBCB0 | 读档后建筑类型字段快照 |
| DJJ83UN78EG23K69NR47DH | 0x64A0E4 | 5 | 0xC3C0 | 保存预期来源身份 |
| B8DM32NIB8J4ND8DNBNTIBIE | 0x64BE75 | 8 | 0xC390 | 检查来源与事件 House |
| KD873HWYFB7DN36G67DUY4BGT32GD | 下表 10 处 | 5/6 | 0xC3D0 | 单位命令控制权 |
| B63N75N698FNE63JF87EN | 0x4C782B | 6 | 0xC310 | 伊万炸弹引爆权限 |
| L48XN65KU0NYTS523HY8GJEDY63KH | 0x4FA35D | 0 | 0xC400 | 生产索引和 CanBuild |

声明尺寸 0 不能直接判为未启用：生产检查的独有警告与 1117 日志吻合。但特殊安装方式还需结合注入器核实。

## 4. DJJ…：在事件处理时记录来源

### 原注入点

0x64A0C0 附近为网络事件处理路径。0x64A0E4 原指令为 call [eax+0x18]，随后把返回值保存到 ESI 并继续处理事件。此前 EDX 从调用栈参数装入，EDI 保存输入缓冲区相关指针。此处虚函数的完整业务名称、上游连接身份映射没有全部证明。

### Hook 代码及修改

~~~cpp
On_64A0E4(r) {
    expectedHouse = r.EDX; // 全局 0x1006E144
    return RESUME;
}
~~~

它只保存 EDX，不改事件、不拒绝事件。结合下一项警告可确定该全局用于“预期 House”比较。合理用途是先记住来源，让后面的载荷不能冒充其他 House；不能把这一次赋值称为完整认证。

### 例子和风险

收到来源上下文为 House 1 的命令，先记下 1，下一组再检查载荷是否也写 1。需要核对所有解包入口是否必经此处、有无重入或旧值残留。单一全局存储值得检查，但不是已经发现串号。

## 5. B8DM…：事件不能冒充另一个 House

### 原注入点

0x64BE75 在事件解包循环。原逻辑先清零载荷区，将事件类型写入 ESP+0x3C，再查类型大小表、复制载荷。按 EventClass 紧凑布局，ESP+0x3E 是局部事件 HouseIndex。这里原指令负责组装事件，没有本 hook 的来源比较。

### Hook 代码

~~~cpp
On_64BE75(r) {
    int claimed = signed_byte_at(r.ESP + 0x3E);
    if (expectedHouse != claimed) {
        Log("Forged house ID detected. Expected: %d, Actual: %d",
            expectedHouse, claimed);
        return 0x64C370;
    }
    return RESUME;
}
~~~

0x64C370 是当前解包函数的收尾返回路径。拒绝会提前退出本次解包函数，不是跳过一条复制指令后照常执行事件。已有多少事件处理完、剩余数据怎样由上层处理，仍需完整调用链或动态跟踪。

### 例子、用途与 RE

预期来源 House 1，载荷自称 House 0，就记录明确警告并退出。这符合阻止冒充对手下命令的用途。它可影响生产和取消等事件输送，但不能据此说 MINIMCV 会触发；必须有警告、两个编号和更新顺序的证据。目前未证明它导致 1117。

## 6. KD…：10 个事件分支增加控制权检查

### 原引擎的分发逻辑

事件执行函数从 0x4C6CB0 开始，ESI 指向事件，[ESI+2] 是发令 HouseIndex。引擎依据事件类型通过 0x4C8114 跳转表进入分支。下表已直接读当前 EXE 的表项核对编号，再对照本地 EventType 枚举命名。

原流程通常为：解析目标引用得到 EAX → 将对象存入 ESI/EDI → 调用辅助函数 → 检查对象与业务状态 → 执行命令。hook 插在目标已解析、原 ESI 仍指向事件的位置。

| 挂接点 | 事件编号及名称 | 原业务 |
|---|---|---|
| 0x4C6CF8 | 0x01 PowerOn | 检查建筑后恢复供电，后续调用 0x452260 |
| 0x4C6D55 | 0x02 PowerOff | 检查建筑后关闭供电，后续调用 0x452360 |
| 0x4C74D3 | 0x06 Idle | 检查任务状态后处理停止/待命 |
| 0x4C7861 | 0x07 Scatter | 分散命令 |
| 0x4C76C4 | 0x09 Deploy | 检查状态后处理部署 |
| 0x4C7194 | 0x11 Primary | 设主工厂相关处理，虚函数槽 +0x4F0 |
| 0x4C6EDA | 0x15 Repair | 维修相关处理，虚函数槽 +0x19C，参数 -1 |
| 0x4C6F1A | 0x16 Sell | 出售处理 |
| 0x4C6DB2 | 0x1E Archive | 解析对象和另一目标，调用 0x70C610 设置存档目标相关行为 |
| 0x4C71D2 | 0x04/0x05 MegaMission/MegaMissionF | 共享分支，执行任务、目标、目的地等复合单位命令 |

Archive 不是保存游戏。前九处尺寸 6，最后尺寸 5。当前 EXE 的 Archive 后续已有其他跳转，不能声称这里还原了干净原版的全部分支。

### Hook 的统一代码

~~~cpp
OnAnyOfTenSites(r) {
    Techno* target = r.EAX;
    Event* event = r.ESI;
    if (!target) return 0x4C8109;
    int controller = Engine_6339B0(target);
    if (controller != signed_byte(event.HouseIndex)) return 0x4C8109;
    return RESUME;
}
~~~

0x4C8109 是事件执行函数公共结束路径，跳到那里就是不执行本次命令的剩余业务，不是停止游戏。

### 0x6339B0 实际做什么

YRpp 命名为 TechnoClass::GetControllingHouse，机器码不是只读 Owner 编号：

~~~cpp
int GetControllingHouse(Techno* object) {
    House* owner = object.Owner; // +0x21C
    int id = owner.ArrayIndex;  // +0x30
    if (ControlledByPlayer(owner) && CurrentPlayerHouse)
        return CurrentPlayerHouse.ArrayIndex;
    return id;
}
bool ControlledByPlayer(House* owner) {
    if (GameMode != Campaign) return owner == CurrentPlayerHouse;
    return owner.CurrentPlayer || owner.PlayerControl;
}
~~~

正常多人模式中，本机对象返回本机 House 编号，其他对象返回各自 Owner 编号，结果通常仍是目标 Owner 编号。**不能仅因读了本机 CurrentPlayer 就断言两端必然不同。**战役允许其他 House 被本机控制时才有额外替代意义。

### 例子、修改效果与 RE

House 1 发出售命令但目标是 House 0 的工厂：原分支继续进行出售状态检查；hook 则先因 1 != 0 结束事件。出售自己的工厂可以继续。合理用途是防止伪造目标引用操作对手，同时提前拒绝空目标。

设主工厂、出售、部署确实会间接影响生产设施。但这组**没有直接挂 Produce、Suspend、Abandon 分支**，不是取消建造专用检查。要证明它引发 RE，需看到相同事件在两端目标解析、控制权或放行结果不一致。

## 7. B63…：伊万炸弹引爆权限

### 原注入点

0x0A Detonate 事件进入 0x4C7823，解析目标得到 EAX；0x4C782B 保存为 ESI，调用辅助逻辑，检查目标及 [目标+0x38] 后，调用 0x438720。

本地 ObjectClass/BombClass 及函数地址表明：对象 +0x38 是 AttachedBomb，炸弹 +0x28 是 OwnerHouse，0x438720 是 BombClass::Detonate。**这不是工厂判空或设主工厂分支。**

### Hook 代码

~~~cpp
On_4C782B(r) {
    Object* target = r.EAX;
    Event* event = r.ESI;
    if (!target || !target.AttachedBomb) return END_EVENT;
    House* owner = target.AttachedBomb.OwnerHouse;
    House* local = CurrentPlayerHouse;
    bool useLocal;
    if (GameMode != Campaign) useLocal = (owner == local);
    else useLocal = owner.CurrentPlayer || owner.PlayerControl;
    int allowed = (useLocal && local) ? local.ArrayIndex : owner.ArrayIndex;
    return allowed == signed_byte(event.HouseIndex) ? RESUME : END_EVENT;
}
~~~

END_EVENT 为 0x4C8109。判断的是炸弹所属 House，不是被贴炸弹的目标所属 House。例如 House 0 的伊万给 House 1 的车辆贴炸弹，主动引爆权限按炸弹控制方判断，不因为目标车属于 House 1 就允许 House 1 引爆。

hook 判空目标和炸弹，但未显式判空 OwnerHouse；该字段若已异常可导致解引用问题，这是静态前置条件，不是本案已发生证据。1117 没有对应炸弹现场证据。

## 8. L48…：生产之前增加许可检查

### 原注入点和原逻辑

0x4FA350 开始 House 生产处理。到 0x4FA35D，ECX 是 House，EBP 是类型索引，原 ESP+0x28 是对象类别。

原指令 test ebp,ebp; jge 0x4FA36D。非负时调用 0x48DCD0 解析类型、按类别提取字段，再进入分类生产流程；负索引则将相关局部值置零，仍进入后续类别处理，**不是在此立刻报错退出**。

没有穷举下游所有校验，不能说原引擎完全没有限制。可确定的是 hook 额外把 CanBuild 提前作为准入条件。

### Hook 代码

~~~cpp
On_4FA35D(r) {
    House* house = r.ECX;
    int index = r.EBP;
    int kind = int_at(r.ESP + 0x28);
    if (index < 0) {
        Log("Heap ID %d is invalid!", index);
        r.EAX = 2;
        return 0x4FA4A0;
    }
    TechnoType* type = Engine_48DCD0(kind, index);
    if (house.CanBuild(type, false, false) != 1) {
        Log("House ID %d tried to produce %s illegaly!", house.ArrayIndex, type.ID);
        r.EAX = 2;
        return 0x4FA4A0;
    }
    return 0x4FA36D;
}
~~~

CanBuild 的引擎目标为 0x4F7870，必须恰好返回 1 才通过。拒绝设保存 EAX=2，并跳到函数收尾路径；状态 2 的完整业务名称未核实。hook 仅显式检查负索引，不是完整上界保护，也没有显式检查类型解析返回为空。

### 用途、例子与本案

合理用途是防止网络生产命令绕开资格。玩家请求生产 MINIMCV 时，先问当前 House 能否生产，再进入原业务。

若两端科技树、数量、建筑状态或时序此前已不同，可能一端通过、一端拒绝。因此它可能放大分歧，也可能只是暴露更早的不同步。

1117 非法生产警告与本函数精确吻合，是其与本案最直接的联系。但代码没有直接清空 Factory::Object，也未证明这是最初 RE。取消再建假设仍需两端 Produce/Suspend/Abandon 顺序及 CanBuild 返回值。

## 9. FJ…：读档后保存建筑类型基线

### 原注入点

0x67E6DA 在加载游戏初始化后段，原字节为 push esi; push 0x83D600，随后调用 0x4068E0，之后有资源释放等收尾逻辑。

公开 Spawner 同址还有 LoadGame_AfterInit，用于加载信标图片。不能将同址所有功能都归到随机名称，也不能仅因重复声明判定冲突，需核实注入器链顺序。

### Hook 代码

本体调用 DLL RVA 0xBC50 后返回 0，辅助函数只在 LAN/Internet 工作：

~~~cpp
if (GameMode == LAN || GameMode == Internet) {
    for (int i = 0; i < min(BuildingTypes.Count, 4096); ++i) {
        snapshot[i].a = read32(BuildingTypes[i], 0xEB4);
        snapshot[i].b = read32(BuildingTypes[i], 0x170C);
        snapshot[i].c = read8 (BuildingTypes[i], 0x157A);
    }
}
~~~

0xA83C68 对应 BuildingTypeClass::Array，快照基址 0x10061D20，步长 12。三个字段业务名称未独立核实，保留偏移。**不是 House 数组、工厂队列或生产对象快照。**它没有把值写回建筑类型。

### 快照用途

另一辅助函数 RVA 0xBB20 比较同一数组的三个字段，不同就触发故障。因此监测建筑类型在运行时改变有直接证据，防作弊目的属于推断。Mod 是否合法修改这些字段，需要确认字段名称、基线建立及刷新时机，不能直接判定必然误报。

## 10. 关联辅助代码：未计入六个随机名称

### 10.1 建筑字段及本机 House 检查，RVA 0xBB20

除上述字段比较外，还保存首次见到的 CurrentPlayerHouse 指针，后来若改变就进入故障路径。另有时间阈值、当前 House 与另一全局 House 比较、House+0x1F5 标志的条件；另一全局未完全确认，不强行命名具体作弊检测。末尾调用原引擎 0x55E160。

RVA 0x1150 生成指向此函数的 CALL，相对位移推得预定游戏位置 0x55DE9A。**计算出补丁位置不等于已运行验证安装成功。**该原调用点的高层业务未完整定名，不能伪造其原功能。

### 10.2 分块内存校验，RVA 0xC010 / 0xBE10

0xC010 建立 248 块、每块 16 KiB 的 CRC 式基线，总长度 4,063,232 字节。0xBE10 在 LAN/Internet 下每次比较一块，不同则故障，块索引循环，结束转入包装器并到原引擎 0x55DEE0。

~~~cpp
BuildBaseline() {
    for (int i = 0; i < 248; ++i)
        baseline[i] = CrcBlock(memoryBase + i*16384, 16384, seed);
}
CheckOneBlock() {
    if (GameMode == LAN || GameMode == Internet) {
        if (blockIndex >= 248) blockIndex = 0;
        if (CrcBlock(memoryBase + blockIndex*16384, 16384, seed)
                != baseline[blockIndex]) Fault();
        ++blockIndex;
    }
    ContinueOriginalEngine();
}
~~~

内存起点来自 ~[0x100322D8]，种子来自 DLL 全局，未动态还原当前值和全部覆盖范围，不能声称检测整个游戏代码或所有第三方 DLL。

RVA 0x12E0 生成的 CALL 预定位置为 0x55D8B4；另有 0xC0B0 的种子更新/基线入口、0xBB10 的建筑快照入口。完整安装、执行条件仍未追完。评估与 Ares/Phobos 共用时，应调查合法改写是否在基线之后且处于覆盖区；目前没有触发证据。

### 10.3 主动故障函数，RVA 0xBA20

~~~asm
xor esp, esp
or  esp, [0x10032224]
or  esp, edx
or  esp, ecx
or  esp, [0x10032228]
xor edi, edi
; 中间还修改其他寄存器
mov ebp, edi
jmp ebp                 ; 目标为 0
~~~

这是主动破坏栈并跳零的异常/终止路径，不是普通日志函数。多个失败分支先设置不同标记再调用。标记看似用来区分失败类型，但作者解码方式没有私有源码支撑。

**不能将它等同于 1117 的 0x4CA458。**后者在同步诊断阶段解引用 Factory::Object；这里直接跳零是另一条路径。需要更早异常、标记或调用链才能建立关系。

### 10.4 全局重定向桩

RVA 0xBCC0 起还有将引擎 0x65xxxx/0x66xxxx 读写重定向到 DLL 全局 0x1006DD34 的短代码，再返回 0x6539EB、0x660286、0x660600 等位置。全局完整业务与全部安装条件未核实，不能定名为 Factory 状态或 Protocol 开关。

## 11. Protocol=2 与这些检查的关系

五个短函数中未见 Protocol 配置分支；FJ 限制的是 GameMode=3/4，即 LAN/Internet。**GameMode 与 Protocol 是不同维度。**不能说 Protocol=2 自动跳过这些函数。

此结论仅针对函数体，实际是否安装/调用仍需上游路径。公开 __ProtocolZero 函数的 Enable 条件不是整个 DLL 的总开关；Protocol=2 也不等于双击 YURI.exe 的完整旧启动流程。

## 12. 1117 调查优先级与证据缺口

| 项目 | 当前联系 | 需要的证据 |
|---|---|---|
| 生产许可 L48… | 已有精确警告，最直接 | 两端类型、CanBuild、生产/暂停/取消时间线 |
| 来源与 House 校验 | 可提前退出解包，未证明触发 | Forged house 警告、来源更新链、预期和实际编号 |
| KD… 控制权 | 包含设主工厂、出售、部署 | 同一事件两端目标、Owner、发令 House 和放行结果 |
| 字段/内存检查 | 故障路径明确，未证明触发 | 安装和基线时机、覆盖区、标记、异常链 |
| 炸弹引爆检查 | 暂无对应事件现场 | Detonate 事件及现场 |

1117 只有两个玩家；重复 DEBUG 不能算第三端。房主提供 IE 的 except/syringe，玩家 1 只有 RE。0x4CA458 是诊断阶段读取空生产对象的位置，不能单凭此处推断最初 RE。

后续应先找两端同一事件第一次分歧，再决定修改对象。本报告没有禁用检查、修改 DLL 或启动游戏。

## 13. 本地出处与限度

- 当前 DLL 声明表、导出表、各 RVA 机器码；当前 EXE 指令及事件跳转表。
- Ares/YRpp/Syringe.h：寄存器布局。
- Phobos/Phobos/YRpp/EventClass.h、GeneralDefinitions.h：事件布局及编号。
- Phobos/Phobos/YRpp/TechnoClass.h：GetControllingHouse 引擎地址。
- Ares/YRpp/HouseClass.h：ControlledByPlayer、House 字段、CanBuild。
- Ares/YRpp/ObjectClass.h、BombClass.h：AttachedBomb、OwnerHouse、Detonate。
- Phobos/Phobos/YRpp/BuildingTypeClass.h：建筑类型数组地址。
- Ares/yrpp-spawner/src/Spawner/Spawner.Hook.cpp：同址公开读档 hook。
- Ares/yrpp-spawner 的 README、.gitmodules、Spawner.vcxproj：Hardened 使用 Private 子模块，本地缺实现。

公开源码用于解释对上机器码的结构和名称，不能替代当前 DLL 的私有实现。未定名字段、未完成的动态安装链明确保留未知，不应把本报告视为完整源码还原。
