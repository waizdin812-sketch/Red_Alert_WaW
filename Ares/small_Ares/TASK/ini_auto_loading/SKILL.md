---
name: yr-exe-ini-autoload-patching
description: 为当前 NPatch #357 的 gamemd_357_jump.exe 开发、审查或排查静态 EXE 注入功能，尤其是从 small_Ares.cpp 迁移 Rules INI 自动装载逻辑时使用。仅适用于已核验的 Yuri's Revenge 1.001 可执行文件和 0x004FB64B 生产完成 Hook，不用于通用 PE 修改或其他游戏版本。
---

# YR EXE INI AutoLoad Patching

## 已验证的事实

先区分“实测成功”和“仅静态验证”，不要用日志是否出现替代功能验证。

- `patch_init_auto_load_log.py` 当前生成的 EXE 已由用户实测成功：生产配置了 `AutoLoad`/`AutoLoadInf` 的单位后，乘员会自动装载。
- 该脚本的 `small_ares_hook.log` 尚未实测写入成功。自动装载成功不代表其日志子程序正确；以后不要把此日志作为核心功能的验收条件。
- `../log_write/patch_make_units_log.py` 的最小文件日志功能已实测成功，可作为 Win32 IAT 文件写入的基准实现。
- `../auto_loading/patch_357_jump_bfrt_autoload.py` 的“BFRT 固定装载 4 个 E1”已实测成功，可作为创建乘员和加入运输载具的基准实现。
- `small_Ares.cpp` 的 `LoadPassengers_ini` 已通过 DLL 证明 Rules INI 读取和高层语义可行，但不能逐行照搬其 C++ 执行顺序到裸 x86 桩。
- 忽略 `small_Ares.cpp` 中 `[AutoLoad0]` 等 legacy 后备方案。本 Skill 只处理单位类型段中的 `AutoLoad` 和 `AutoLoadInf`。

## 固定目标

本目录脚本只支持以下源文件身份：

```text
文件：gamemd_357_jump.exe
SHA-256：d33a5271b0b79ef6b3ff8160458e23e9a4346e075811970695497c12700c4e8f
PE 时间戳：0x3BDF544E
Hook VA：0x004FB64B
原始 5 字节：E8 50 EB FC FF
原始调用：FactoryClass::CompletedProduction，VA 0x004CA1A0
继续地址：0x004FB650
```

任一身份不符都应停止生成，不要把地址猜测迁移到其他 EXE。地址和布局必须针对新二进制重新核验。

## 参考文件

处理本任务时按需要读取：

- `patch_init_auto_load_log.py`：当前实测成功的 INI 自动装载实现，是主要行为基线。
- `patch_bfrt_autoload.py`：x86 emitter、公共地址、对象偏移和无日志版本；注意其 Hook 时序可能落后于已实测成功的日志版。
- `../log_write/patch_make_units_log.py`：已实测成功的 Win32 文件写入基线。
- `../auto_loading/patch_357_jump_bfrt_autoload.py`：已实测成功的固定乘员装载基线。
- `../../small_Ares.cpp`：高层语义、函数地址和类布局来源，不是可直接翻译的汇编模板。

## 从 small_Ares.cpp 提取什么

只提取可验证的语义和 ABI 信息：

```text
CCINIClass::INI_Rules 指针槽       0x00887048
CCINIClass vtable                  0x007E1AF4
INIClass::ReadString               0x00528A10 (__thiscall)
InfantryTypeClass 动态数组          0x00A8E348
TechnoTypeClass::ID 偏移            0x24
TechnoClass::Owner 偏移             0x21C
TechnoClass::Location 偏移          0x9C
TechnoClass::Passengers 偏移        0x114
FootClass::Transporter 偏移         0x11C
TechnoTypeClass::OpenTopped 偏移    0x5E4
CreateObject 虚表槽                 0x8C
SetLocation 虚表槽                  0x1B4
Remove 虚表槽                       0xD4
PassengersClass::AddPassenger      0x004733A0
TechnoClass::EnteredOpenTopped     0x00710470
```

高层流程是：取得运输单位类型和 Owner，读取活动的 Rules INI，从 `[运输单位 ID]` 读取 `AutoLoad`；启用时读取逗号分隔的 `AutoLoadInf`；查找每个步兵类型，创建对象并加入运输单位。支持的真值为 `yes`、`true`、`on`、`1`，不区分 ASCII 大小写；两端空格和制表符应去除；最多装载 32 项。

不要照搬以下 C++ 机制：CRT 日志、`strtok_s`、`_stricmp`、异常安全检查以及 legacy 配置缓存。裸 EXE 桩没有这些链接依赖，必须用现有游戏函数、内联扫描和明确的寄存器/栈布局实现。

## Hook 时序是首要不变量

`0x004FB64B` 覆盖的是原始 `CompletedProduction` 调用。当前实测成功的 INI 自动装载桩必须按以下顺序：

```asm
mov ecx, ebx
call 0x004CA1A0          ; 先且仅执行一次原始 CompletedProduction
pushfd
pushad
sub esp, 0x240           ; 再运行 INI 和自动装载逻辑
...
add esp, 0x240
popad
popfd
jmp 0x004FB650
```

此前在原始调用前解引用入口 `ESI`，生产 BFRT 时触发了 `EXCEPTION_ACCESS_VIOLATION`，读取地址为 `FFFFFFFF`，且来不及写日志。把原始调用移到入口后，自动装载实测成功。因此：

- 复杂逻辑不得在 `CompletedProduction` 之前把入口 `ESI` 当成安全的已生产单位。
- 原始调用必须恰好执行一次，不能遗漏或在退出路径重复执行。
- 所有早退分支必须汇合到统一的现场恢复和 `0x004FB650` 跳转。
- 最小日志桩可以在原始调用前写常量日志，因为它完全不解引用 `ESI`；这不能证明复杂单位逻辑也可以提前执行。

## 本地栈布局与 ReadString

`pushfd; pushad; sub esp, 0x240` 后，以当前 `ESP` 为本地块基址：

```text
+0x00 transport
+0x04 transport type
+0x08 owner
+0x0C Rules INI
+0x10 next token
+0x14 loaded count
+0x18 passenger type
+0x1C passenger object
+0x20 AutoLoad buffer (0x20 bytes)
+0x40 AutoLoadInf buffer (0x200 bytes)
```

`INIClass::ReadString` 是 `__thiscall`：`ECX` 放 `CCINIClass*`，栈上传 5 个显式参数：section、key、default、buffer、buffer size。当前代码压入这 5 个参数后：

```text
[esp+0x14] = local +0x04 = transport type
[esp+0x20] = local +0x0C = Rules INI
```

所以调用前的正确指令是：

```asm
mov eax, [esp+0x14]
add eax, 0x24            ; section = transportType->ID
push eax
mov ecx, [esp+0x20]      ; this = saved Rules INI
call 0x00528A10
```

不要把 `[esp+0x20]` “修正”为 `[esp+0x1C]`。曾经误数成 4 个参数并作出过这个错误判断；实际是 5 个显式参数。

## ASCII 比较器

比较器必须保持 `EDX` 作为右侧字符串指针。正确核心编码是：

```asm
mov cl, [eax]            ; 8A 08
mov ch, [edx]            ; 8A 2A
...                      ; 分别把 A-Z 转为小写
cmp cl, ch               ; 38 E9
```

已发现并修复过两类错误：

- `8A 32` 是 `mov dh,[edx]`，会修改 `EDX` 的高字节并破坏右侧字符串指针。
- `38 F5` 比较了错误的 8 位寄存器，导致 `yes` 等真值无法匹配；正确编码是 `38 E9`。

生成后应直接断言正确编码存在、错误编码不存在，而不是只检查字符串常量是否被嵌入。

## 乘员查找与装载

`DynamicVectorClass<InfantryTypeClass*>` 在此版本中的关键布局为：

```text
Items = array + 0x04
Count = array + 0x10
```

逐项比较 `type->ID` 与裁剪后的 `AutoLoadInf` token。调用内部 ASCII 比较器时，如果索引保存在易被调用覆盖的寄存器中，必须显式保存和恢复。

创建乘员时以已实测的固定 BFRT 补丁顺序为准：

```text
CreateObject(owner)
SetLocation(transport->Location)
Remove()
若 OpenTopped 则 EnteredOpenTopped(passenger)
passenger->Transporter = transport
PassengersClass::AddPassenger(passenger)
```

这与 `small_Ares.cpp` 中若干 C++ 调用的文字顺序不完全一致。裸桩中不要为了“贴近源码”擅自重排已实测成功的对象生命周期操作。

## 日志经验与已知缺陷

核心自动装载不依赖日志。日志失效时先保持自动装载路径不变，单独最小化验证文件写入。

`patch_make_units_log.py` 已证明以下 IAT 槽在目标 EXE 中可用：

```text
WriteFile       0x007E11A0
CreateFileA     0x007E11BC
SetFilePointer  0x007E11C0
CloseHandle     0x007E11E0
wsprintfA       0x007E14B0（仅日志版使用，未作为最小基线验证）
```

当前 `patch_init_auto_load_log.py` 的 `log_write_cstr` 有一个重要风险：它先把字符串长度放进 `EDX`，随后调用 `CreateFileA` 和 `SetFilePointer`，最后才 `push edx` 传给 `WriteFile`。`EDX` 是 caller-saved，Win32 调用可覆盖它。这可以解释文件被创建但内容为空或长度错误。用户已经确认不需要日志，因此不要为了日志再扰动已成功的自动装载代码。

以后确需日志时，复用 `patch_make_units_log.py` 的成功经验：

- 固定字符串直接压入立即数长度。
- 动态字符串长度保存在本地栈或明确保存的非易失位置，不得跨 API 调用依赖 `EAX`、`ECX`、`EDX`。
- 第一条诊断日志应放在 Hook 入口且不依赖 INI 条件，避免所有早退都发生在日志调用之前。
- 先单独验证常量日志，再逐步加入 INI 和对象逻辑。

## PE 注入要求

生成器必须保持这些防护：

1. 校验源 SHA-256、PE32 Magic、时间戳和 Hook 原始字节。
2. 确认节表有一个全零的 40 字节新节头槽位。
3. 拒绝已有同名注入节的输入。
4. 若最后一个节后存在 overlay，拒绝移动或覆盖它。
5. 按 `SectionAlignment` 和 `FileAlignment` 对齐新 RVA/RAW。
6. 新节设为 code/read/write/execute，即 `0xE0000020`。
7. Hook 写成 `E9 rel32`，并反算确认目标等于新节入口。
8. 更新节数、`SizeOfImage` 和 PE checksum。
9. 对比原文件，允许变化的范围仅限节数、`SizeOfImage`、checksum、新节头和 5 字节 Hook；新节数据只能追加。
10. 写出后重新读取并再次运行同一验证，不只验证内存中的 `bytearray`。

静态验证还应确认：

- `CompletedProduction` 的直接调用目标正确且恰好出现一次。
- `ReadString`、`EnteredOpenTopped`、`AddPassenger` 的 rel32 目标正确。
- 所需 IAT 间接调用编码为 `FF 15 <slot VA>`。
- `AutoLoad\0`、`AutoLoadInf\0` 和真值字符串实际位于 payload 中。
- payload 没有旧的错误比较编码。

## 实现和排错流程

1. 先运行并保留当前成功输出的 SHA-256，不要在同一次修改中重构 emitter、INI、乘员生命周期和日志。
2. 用最小补丁证明 Hook 会触发。文件日志可参考 `patch_make_units_log.py`。
3. 用固定 BFRT/E1 补丁证明对象创建与入舱，不读取 INI。
4. 从 `small_Ares.cpp` 提取 Rules 指针、函数 ABI、键名和语义；不要搬运 legacy 方案。
5. 加入 `ReadString` 时先核算每一次 `push` 后的栈偏移，并记录基址变化。
6. 加入布尔解析时检查指针寄存器不会被 8 位子寄存器写坏。
7. 加入 token 和动态类型查找，再复用已验证的乘员生命周期序列。
8. 每次修改后运行脚本自身的 PE 验证，再做独立的调用目标和机器码断言。
9. 运行时用直接启动的重命名 `gamemd.exe` 验证；不要假定 Syringe 或 DLL 参与。
10. 以实际运输单位内乘员为核心成功标准。日志只是辅助信号。

测试 INI 示例：

```ini
[BFRT]
AutoLoad=yes
AutoLoadInf=E1,E1,E1,E1
```

至少再测试一个混合列表、大小写变化、两端空白、未知步兵 ID 和未配置 `AutoLoad` 的普通单位。任何崩溃都先检查 `CompletedProduction` 时序、栈平衡、`ECX` this 指针和虚表调用对象，再检查业务解析。
