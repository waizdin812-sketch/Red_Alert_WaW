# BFRT 自动补充并装载 E1 的独立 EXE Code Cave 技能

## 1. 目标、最终产物与边界

本技能完整记录如何在 Yuri's Revenge 1.001 的既有补丁基线
`gamemd_357_jump.exe` 上，以**独立 PE 新节和裸 x86 Code Cave**实现：每当正常生产
完成一辆 `BFRT`（Battle Fortress）后，立即检查其当前乘员数，不足 4 人时使用
BFRT 所属 `HouseClass` 原生创建 `E1`，直接加入乘客链，最终补到 4 人。

最终输入、输出和生成器均位于：

```text
D:\wenjian\moxing\qt5\Red_Alert_WaW\gamemd_357_jump.exe
D:\wenjian\moxing\qt5\Red_Alert_WaW\gamemd_357_jump_bfrt.exe
D:\wenjian\moxing\qt5\Red_Alert_WaW\Ares\small_Ares\TASK\auto_loading\patch_bfrt_autoload.py
D:\wenjian\moxing\qt5\Red_Alert_WaW\Ares\small_Ares\TASK\auto_loading\patch_357_jump_bfrt_autoload.py
```

约束如下：

- 输入必须保持不变，输出写成另一个文件。
- 必须保留 `gamemd_357_jump.exe` 中已经存在的所有跳过/修改逻辑。
- 不依赖 Syringe、Ares DLL、Phobos DLL 或运行时注入。
- 不修改 INI，不让 E1 先出现在地图再执行进入命令。
- 使用游戏原生对象创建和乘客管理方法，不能手工伪造完整对象。
- 对玩家、AI 和联机参与方走同一确定性生产事件，不以本地玩家为过滤条件。
- 只能针对已经确认的二进制基线；不允许仅凭相同文件名给未知 EXE 打补丁。

当前状态必须准确区分：PE 结构、补丁范围和生成结果已经静态验证；单机生产、卸载、
出售、死亡、存读档、AI 和联机同步仍需实际游戏运行验证。

## 2. 最终基线和可复现结果

输入文件的识别信息：

```text
文件              gamemd_357_jump.exe
格式              PE32 / x86
ImageBase         0x00400000
PE 时间戳         0x3BDF544E
原节数量          8
文件大小          5,562,368 bytes
SHA-256           d33a5271b0b79ef6b3ff8160458e23e9a4346e075811970695497c12700c4e8f
Hook 原始字节     0x004FB64B: E8 50 EB FC FF
原始调用目标      0x004CA1A0
```

该输入没有 `.imny`、没有 `.bfrt`、没有 overlay，且 PE 节表和第一个节 Raw Data
之间有至少一个 40 字节节头的空白空间，因此可以安全追加一个节头而不搬移原节。

最终输出：

```text
文件              gamemd_357_jump_bfrt.exe
SHA-256           03fde833f6b31d59f95d22e199937762e4b9ae2fcc3a587a3454da7a78c3ae73
新增节            .bfrt
新增节 VA         0x00C4A000
payload 大小      324 bytes
新增节 Raw Size   0x1000
节属性            0xE0000020 (Code | Execute | Read | Write)
Hook              0x004FB64B -> near JMP 0x00C4A000
返回              0x004FB650
```

这些哈希只描述本次确定产物。生成器以输入 SHA-256、PE 时间戳、PE32 Magic 和 Hook
原始字节多重拒绝错误基线；换版本时必须重新逆向，不能删除校验后强行生成。

## 3. 从原型到最终 EXE 的完整演进

### 3.1 先定位低频、语义正确的事件

最初用 Syringe DLL 做诊断探针。逐帧挂 `TechnoClass_AI`、`FootClass_AI`、
`UnitClass_AI` 等路径会随对象数量增长，日志量和性能开销都不可接受；而且“对象正在
AI”不等于“工厂刚完成生产”。最终选择正常单位生产完成路径：

```text
Hook VA             0x004FB64B
入口语义            HouseClass_UnitFromFactory 中完成生产
ESI                  刚生产完成的 TechnoClass*
EBX                  对应 FactoryClass*
原始指令            call FactoryClass::CompletedProduction
原始调用目标        0x004CA1A0
下一条地址          0x004FB650
```

该事件对每个正常生产完成对象触发一次，覆盖步兵、载具和飞机；建筑放置不走这里。
目标 BFRT 是载具，因此该范围满足需求。这里不使用曾调查过的 `0x00531413`：它属于
特定加载画面绘制路径，不是通用生产或开局入口。也不使用后来判断错误的
`0x004D718C` 方案。

### 3.2 DLL 阶段只用于确认语义和原生调用链

`Ares\small_Ares\small_Ares.cpp` 中的原型验证了以下过程可行：

该 DLL 原型中的单用途核心函数最终命名为
`LoadPassengers_simple_fortress_e1`，专用步兵类型查找函数命名为
`FindInfantryType_simple_fortress_e1`。统一使用 `simple_fortress_e1` 后缀是为了明确
它只服务于要塞 `BFRT` 和乘员 `E1`，不能将其误认为可配置的通用运输载具装载框架。

1. 生产完成后从 `ESI` 取得 `TechnoClass*`。
2. 通过对象虚函数得到 `TechnoTypeClass*`。
3. 比较类型 ID 是否为 `BFRT`。
4. 在 `InfantryTypeClass::Array` 中查找 ID 为 `E1` 的类型。
5. 调用 `InfantryTypeClass::CreateObject(pTransport->Owner)`。
6. `SetLocation(pTransport->Location)`。
7. `Remove()`，避免新步兵留在地图对象集合中。
8. 按原版 OpenTopped 和乘客方法把它接入运输载具。

DLL 原型还记录 `UnitProducedProbe` 和 `BFRTPassengers` 日志，用来区分 Hook 未命中、
类型识别失败、缺失 E1、容量不足和创建失败。最终独立 EXE 不包含 C++ 运行库、日志、
`VirtualQuery` 或 Syringe 宏；只把已经确认的最小原生逻辑翻译成位置明确的机器码。

### 3.3 从 DLL 转为裸 EXE 时的原则

裸 Code Cave 没有 DLL 生命周期、异常处理和高级容器，因此必须做到：

- 只依赖目标 EXE 已有的函数和数据。
- 所有 `thiscall` 的 `this` 放入 `ECX`，普通参数按逆序压栈。
- 对固定游戏 VA 使用 `call rel32`；对虚函数从 vtable 取函数指针间接调用。
- 对所有可能为空的指针逐级检查。
- 保护 Hook 现场所有通用寄存器与 EFLAGS。
- 明确维护局部栈布局，不能靠碰巧未变化的寄存器保存长期对象。
- 先重放被覆盖的原始调用，且恰好一次，再执行附加逻辑。
- 所有分支和相对调用位移由生成器计算，不复制某次构建的硬编码 displacement。

## 4. 已确认的地址、对象布局与虚函数槽

最终公共 payload 生成器使用：

```text
HOOK_VA                    0x004FB64B
HOOK_RETURN_VA             0x004FB650
COMPLETED_PRODUCTION_VA    0x004CA1A0
INFANTRY_TYPE_ARRAY_VA     0x00A8E348
ENTERED_OPEN_TOPPED_VA     0x00710470
PASSENGERS_ADD_VA          0x004733A0
TARGET_PASSENGERS          4
```

YR 1.001 对象偏移和虚表槽：

| 含义 | 偏移/槽 | 使用对象 |
|---|---:|---|
| 类型 INI ID | `+0x24` | `ObjectTypeClass`/派生类型 |
| Owner | `+0x21C` | BFRT `TechnoClass` |
| Location | `+0x9C` | BFRT `ObjectClass` |
| Passengers 容器 | `+0x114` | BFRT |
| FirstPassenger | `+0x118` | BFRT |
| Transporter | `+0x11C` | E1 `FootClass` |
| OpenTopped | `+0x5E4` | BFRT `TechnoTypeClass` |
| CreateObject 虚槽 | `+0x8C` | E1 `InfantryTypeClass` vtable |
| Remove 虚槽 | `+0xD4` | 新 E1 vtable |
| SetLocation 虚槽 | `+0x1B4` | 新 E1 vtable |

`INFANTRY_TYPE_ARRAY_VA` 指向 YRpp 动态数组对象，payload 按以下布局读取：

```text
[0x00A8E348 + 0] = InfantryTypeClass** Items
[0x00A8E348 + 4] = Count
```

数组遍历时先检查 `Items != nullptr`、`Count > 0`，再读取每个类型指针。类型 ID 使用
`+0x24` 的内联字符串，不调用 CRT 的 `strcmp`：

```text
BFRT 检查：dword [ID+0] == 'BFRT' && byte [ID+4] == 0
E1 检查：  word  [ID+0] == 'E1'   && byte [ID+2] == 0
```

x86 little-endian 立即数分别为 `0x54524642` 和 `0x3145`。这是严格、区分大小写的
精确 ID 检查；不会把前缀相同的其他类型误判为目标。

## 5. 最终 payload 的控制流和调用约定

### 5.1 入口、原始语义和现场保护

Hook 覆盖的是完整 5 字节 `CALL`：

```asm
004FB64B  E8 50 EB FC FF    call 004CA1A0
```

入口改为 5 字节 near jump。Code Cave 开头必须主动重放原调用：

```asm
pushfd
pushad
mov  ecx, ebx
call 004CA1A0               ; FactoryClass::CompletedProduction(this=EBX)
sub  esp, 18h               ; 24 bytes 局部区
```

`pushfd` 保存 Hook 前 EFLAGS，`pushad` 保存 EAX、ECX、EDX、EBX、原 ESP、EBP、ESI、
EDI。调用原函数发生在保护之后，因此其返回值和 clobber 不会泄漏到原流程，但它的
游戏状态副作用得到保留。不能先执行自定义对象创建再完成原生产，因为那会改变事件
时序和对象注册状态。

### 5.2 局部栈布局

`sub esp, 0x18` 后以当前 ESP 为基准使用 6 个 dword：

```text
[esp+00]  E1 InfantryTypeClass*
[esp+04]  E1 vtable 中的 CreateObject 函数地址
[esp+08]  BFRT TechnoTypeClass*
[esp+0C]  BFRT TechnoClass*
[esp+10]  当前乘客指针/遍历临时值
[esp+14]  还需要创建的 E1 数量
```

之所以把 BFRT 指针从保存区恢复后立即写入 `[esp+0C]`，是因为后续原生调用允许破坏
caller-saved 寄存器。`pushad` 保存的原 ESI 位于局部区之上的保存区，最终机器码用：

```asm
mov esi, [esp+24h]
```

取回 Hook 入口时的 BFRT；偏移来自 `0x18` 局部区 + `pushad` 保存框架中 ESI 的位置。

### 5.3 识别 BFRT

等价逻辑：

```asm
mov  esi, [saved original ESI]
test esi, esi
jz   done
mov  [esp+0Ch], esi

mov  eax, [esi]              ; BFRT vtable
test eax, eax
jz   done
mov  ecx, esi
call dword ptr [eax+0ACh]    ; GetTechnoType，payload 中使用该已确认虚槽
test eax, eax
jz   done
mov  [esp+08h], eax
cmp  dword ptr [eax+24h], 54524642h
jne  done
cmp  byte ptr [eax+28h], 0
jne  done
```

注意：公共脚本中直接机器码 `FF 90 AC 00 00 00` 表示调用 `vtable+0xAC` 的
GetTechnoType；它不是上表中另外三个已命名虚函数槽之一，维护文档时不能遗漏。

### 5.4 查找 E1 类型

等价逻辑：

```asm
mov  eax, [00A8E348h]        ; Items
test eax, eax
jz   done
mov  ecx, [00A8E34Ch]        ; Count
test ecx, ecx
jle  done

find_e1:
mov  edx, [eax]
test edx, edx
jz   next_type
cmp  word ptr [edx+24h], 3145h
jne  next_type
cmp  byte ptr [edx+26h], 0
je   found_e1
next_type:
add  eax, 4
dec  ecx
jnz  find_e1
jmp  done
```

找到后保存类型指针，并缓存其 CreateObject 虚函数地址：

```asm
mov [esp+00h], edx
mov eax, [edx]
test eax, eax
jz  done
mov eax, [eax+8Ch]
test eax, eax
jz  done
mov [esp+04h], eax
```

### 5.5 计算当前乘客数并只补差额

不能无条件创建 4 个，否则已有乘客的 BFRT 会得到超过目标数量或改变既有乘员。
payload 从 `BFRT+0x118` 的 FirstPassenger 开始，通过每个乘客对象的
`FootClass+0x118` 链到下一位，最多数到 4：

```asm
mov esi, [esp+0Ch]
mov eax, [esi+118h]
xor ecx, ecx

count_loop:
test eax, eax
jz   count_done
inc  ecx
cmp  ecx, 4
jge  done                    ; 已有至少 4 人，无操作
mov  eax, [eax+118h]
jmp  count_loop

count_done:
mov eax, 4
sub eax, ecx
mov [esp+14h], eax           ; 需要创建 4-current
```

该实现的目标是“补足到 4”，不是“确保为空后创建固定编组”，也不会替换玩家已经装入
的其他步兵。

### 5.6 原生创建 E1

每轮先读取 BFRT Owner，再调用 E1 类型的 `CreateObject(owner)`：

```asm
create_loop:
cmp dword ptr [esp+14h], 0
jle done

mov  esi, [esp+0Ch]
mov  eax, [esi+21Ch]         ; HouseClass* Owner
test eax, eax
jz   done
push eax                     ; owner 参数
mov  ecx, [esp+04h]          ; 注意 push 后栈偏移整体 +4，原 [esp+00]
call dword ptr [esp+08h]     ; 同理，原 [esp+04] 的 CreateObject
test eax, eax
jz   done
dec  dword ptr [esp+14h]
mov  [esp+10h], eax          ; 新 E1
```

公共脚本的实际字节精确处理了 `push owner` 导致的临时栈偏移。这里使用 BFRT Owner，
而不是 `HouseClass::Player`，因此 AI 或其他联机 House 生产的 BFRT 也创建属于其自身的
E1；这是联机确定性的必要条件之一。

### 5.7 设置位置并从地图对象集合移除

`SetLocation` 需要 CoordStruct 值参数。payload 把 BFRT 的三个坐标 dword 压栈，令
新 E1 在移除前具有合理位置：

```asm
mov  edi, eax                ; new E1
mov  edx, [esp+0Ch]          ; BFRT
push dword ptr [edx+0A4h]    ; Z
push dword ptr [edx+0A0h]    ; Y
push dword ptr [edx+09Ch]    ; X
mov  eax, [edi]
mov  ecx, edi
call dword ptr [eax+1B4h]    ; SetLocation(CoordStruct)
```

随后重新从局部区取 E1，检查 vtable 和 `Remove` 函数指针，再调用：

```asm
mov edi, [esp+10h]
mov eax, [edi]
test eax, eax
jz   done
mov eax, [eax+0D4h]
test eax, eax
jz   done
mov ecx, edi
call eax                     ; Remove()
```

顺序必须是创建、设置位置、`Remove()`、再接入乘客链。这样 BFRT 第一次进入后续游戏
逻辑时 E1 已经是乘员，不会先作为地图步兵出现再自行寻路进入载具。

### 5.8 OpenTopped 通知、Transporter 和乘客链

最终 stub 的顺序是：若 BFRT 类型 `OpenTopped` 非零，先调用原版通知；再写 E1 的
Transporter；最后调用 `PassengersClass::AddPassenger`：

```asm
mov  eax, [esp+08h]          ; BFRT type
cmp  byte ptr [eax+5E4h], 0
je   skip_open_topped
push dword ptr [esp+10h]     ; push 前的 new E1
mov  ecx, [esp+10h]          ; push 后原 BFRT [esp+0C] 变 [esp+10]
call 00710470h               ; EnteredOpenTopped(passenger)

skip_open_topped:
mov  esi, [esp+0Ch]          ; BFRT
mov  eax, [esp+10h]          ; E1
mov  [eax+11Ch], esi         ; passenger->Transporter = BFRT
push eax
lea  ecx, [esi+114h]         ; &BFRT->Passengers
call 004733A0h               ; PassengersClass::AddPassenger(E1)
jmp  create_loop
```

这里记录的是**最终机器码的真实顺序**。早期 DLL 原型曾把 `AddPassenger`、
`Transporter` 和 `EnteredOpenTopped` 写成另一排列；不能用早期 C++ 片段替代最终 stub
审计。最终行为仍需通过卸载、死亡和 OpenTopped 游戏测试确认。

### 5.9 退出和现场恢复

所有正常完成和失败分支统一进入：

```asm
done:
add esp, 18h
popad
popfd
jmp 004FB650h
```

因此自定义逻辑不会把寄存器或比较标志带回原函数。失败采用 fail-closed：任何空指针、
找不到 E1、无 vtable、无函数指针或 CreateObject 返回空都停止附加逻辑，但原始
CompletedProduction 已完成，原流程继续，不应阻止 BFRT 正常出厂。

## 6. Python 微型汇编器

`patch_bfrt_autoload.py` 的 `X86` 类负责构造 payload：

- `emit(bytes)` 追加确定机器码。
- `label(name)` 记录当前代码偏移。
- `branch(opcode, label)` 预留 4 字节 rel32，并在 `finish()` 中回填。
- `call(va)` 根据 `target - next_instruction_va` 编码 `E8 rel32`。
- `jump(va)` 同理编码 `E9 rel32`。
- `finish()` 拒绝未定义标签并返回最终 bytes。

分支统一采用 near rel32，而非 short rel8，可避免 payload 修改后跳转距离超过 127 字节。
所有固定游戏调用和最终返回都由实际 `stub_va` 计算。`build_stub(base_va)` 因此可同时
用于旧 `.imny` 代码洞和新 `.bfrt` 节，而不会依赖某一个固定 Cave 地址。

公共脚本还包含：

```text
u16/u32             小端 PE 字段读取
align               2 的幂对齐
rva_to_offset       根据节表把 RVA 映射到文件偏移
pe_checksum         计算并更新 PE Optional Header CheckSum
build_stub          构造 324 字节独立机器码
```

`patch_bfrt_autoload.py` 原本面向旧 `gamemd_initmoney.exe`，会把 stub 追加到已有
`.imny`。最终基线没有 `.imny`，所以不能直接运行它的 `main()`；
`patch_357_jump_bfrt_autoload.py` 只通过 `importlib.util` 导入它并复用上述函数和地址，
自身负责在正确输入上新增 `.bfrt`。

## 7. 新增 `.bfrt` 节的完整 PE 方法

### 7.1 解析和拒绝条件

专用生成器每次从 `gamemd_357_jump.exe` 读取，不在输出上二次打补丁。依次验证：

1. SHA-256 必须等于固定基线哈希。
2. DOS Header `e_lfanew` 指向 `PE\0\0`。
3. COFF 时间戳必须为 `0x3BDF544E`。
4. Optional Header Magic 必须为 `0x10B`（PE32）。
5. 新节头位置 `section_table + NumberOfSections * 40` 的 40 字节必须为零。
6. 新节头不能越过第一个节的 `PointerToRawData`。
7. 不能已经存在 `.bfrt`。
8. 所有节的最大 Raw 末端必须等于文件长度；否则存在 overlay，脚本拒绝移动或覆盖。
9. `0x004FB64B` 映射到文件后必须仍为 `E8 50 EB FC FF`。

这些检查共同防止损坏未知补丁、覆盖节数据、吞掉安装器/签名 overlay 或重复加节。

### 7.2 RVA、Raw Offset 和大小计算

遍历所有原节计算：

```text
last_virtual_end = max(VirtualAddress + max(VirtualSize, SizeOfRawData))
last_raw_end     = max(PointerToRawData + SizeOfRawData)

new_rva = align(last_virtual_end, SectionAlignment)
new_raw = align(last_raw_end, FileAlignment)
new_va  = ImageBase + new_rva

virtual_size = len(build_stub(new_va))
raw_size     = align(virtual_size, FileAlignment)
```

本次实际得到 `new_va = 0x00C4A000`、`virtual_size = 324`、`raw_size = 0x1000`。
如果 `new_raw` 晚于原 EOF，先补零到对齐位置，再写 stub，最后补零到 Raw Size。

### 7.3 IMAGE_SECTION_HEADER

新增节头以 `<8sIIIIIIHHI` 写入：

```text
Name                    .bfrt\0\0\0
VirtualSize             payload 实际长度
VirtualAddress          new_rva
SizeOfRawData           raw_size
PointerToRawData        new_raw
PointerToRelocations    0
PointerToLinenumbers    0
NumberOfRelocations     0
NumberOfLinenumbers     0
Characteristics         0xE0000020
```

`0xE0000020` 包含 code、execute、read、write。当前 payload 本身不存可变全局状态，理论上
写权限并非功能必须，但它延续现有 Code Cave 生成约定。若以后收紧为 RX，必须重新测试
目标 Windows/加载器兼容性。

### 7.4 必须更新的 PE 字段

```text
COFF NumberOfSections += 1
OptionalHeader.SizeOfImage = align(new_rva + virtual_size, SectionAlignment)
OptionalHeader.CheckSum    = 重新计算
```

Hook 写入：

```python
b"\xE9" + pack("<i", new_va - (HOOK_VA + 5))
```

PE checksum 计算时先将 CheckSum 字段视为 0，再写入结果。新增节在文件末尾，旧节不搬移，
因此原来的所有 RVA 和 Raw Offset 保持不变。

## 8. “保留输入不变”的精确定义与差异审计

输入文件绝不以写模式打开；输出单独写到：

```text
D:\wenjian\moxing\qt5\Red_Alert_WaW\gamemd_357_jump_bfrt.exe
```

输出在原文件长度范围内允许改变的只有：

- COFF `NumberOfSections` 两字节；
- Optional Header `SizeOfImage` 四字节；
- Optional Header `CheckSum` 四字节；
- 原空白位置中的新 40 字节节头；
- Hook `0x004FB64B` 对应文件位置的五字节。

原 EOF 之后是对齐填充和新增 `.bfrt` Raw Data。差异审计应逐字节比较 `zip(input,
output)`，建立上述 allowed-offset 集合，任何其他原范围差异都必须使验证失败。不要只看
节数量和程序能否启动；旧代码中多改一个字节也可能破坏原有跳过功能。

## 9. 构建和静态验证

### 9.1 生成命令

```bat
cd /d D:\wenjian\moxing\qt5\Red_Alert_WaW
python -m py_compile Ares\small_Ares\TASK\auto_loading\patch_357_jump_bfrt_autoload.py
python Ares\small_Ares\TASK\auto_loading\patch_357_jump_bfrt_autoload.py
```

可用环境变量覆盖输出路径，但不能覆盖输入哈希要求：

```bat
set BFRT_357_OUTPUT=D:\somewhere\test.exe
python Ares\small_Ares\TASK\auto_loading\patch_357_jump_bfrt_autoload.py
```

本次生成器打印：

```text
source sha256: d33a5271b0b79ef6b3ff8160458e23e9a4346e075811970695497c12700c4e8f
output sha256: 03fde833f6b31d59f95d22e199937762e4b9ae2fcc3a587a3454da7a78c3ae73
BFRT hook: 0x004FB64B -> 0x00C4A000
stub size: 324; section raw size: 0x1000
created: D:\wenjian\moxing\qt5\Red_Alert_WaW\gamemd_357_jump_bfrt.exe
```

### 9.2 必须独立检查的项目

生成器自身成功不是充分证明；验证器应重新解析输出，至少断言：

1. 输入哈希仍为固定值，证明未覆盖。
2. 输出为 PE32，时间戳和 ImageBase 未意外改变。
3. 节数量从 8 变 9，且恰好一个 `.bfrt`。
4. `.bfrt` VA、Raw Offset、VirtualSize、RawSize 均对齐且不重叠。
5. `.bfrt` 起始字节完全等于 `build_stub(section_va)`。
6. Hook 首字节为 `E9`，解码目标恰好是 `.bfrt` VA。
7. stub 最后跳回 `0x004FB650`。
8. payload 的三个固定 `E8 rel32` 目标恰为：

   ```text
   0x004CA1A0  CompletedProduction
   0x00710470  EnteredOpenTopped
   0x004733A0  PassengersClass::AddPassenger
   ```

9. `SizeOfImage == align(.bfrt RVA + VirtualSize, SectionAlignment)`。
10. 清零 CheckSum 字段后重新计算的 checksum 等于存储值。
11. 原文件范围的字节差异全部属于第 8 节允许集合。
12. 输出 EOF 等于 `.bfrt PointerToRawData + SizeOfRawData`，无意外尾数据。

如果安装了 Visual Studio 工具，也可辅助检查：

```bat
dumpbin /headers gamemd_357_jump_bfrt.exe
dumpbin /rawdata /section:.bfrt gamemd_357_jump_bfrt.exe
```

但 `dumpbin` 不能替代 Hook 目标解码和逐字节差异审计。

## 10. 游戏内验证矩阵

静态正确不等于游戏语义正确。至少按以下顺序测试，并保留每项结果：

### 10.1 基本生产

1. 单机遭遇战正常生产一辆空 BFRT。
2. 出厂后立即查看乘员，应为 4。
3. 卸载，确认出现 4 个可控制的 E1。
4. 检查 E1 阵营、颜色、控制权和 BFRT Owner 一致。
5. 确认没有 4 个 E1 短暂出现在工厂口或地图后再进入。

### 10.2 补差额语义

需要构造生产完成时已有 0、1、2、3、4、超过 4 名乘员的情形；如果正常生产机制难以
构造，可在调试版断点或测试补丁中设置乘客链。期望分别创建 4、3、2、1、0、0 人。
同时验证已有乘员不被删除或替换。

### 10.3 生命周期和运输规则

- BFRT 卸载、重新装载。
- BFRT 被出售。
- BFRT 正常死亡、爆炸、被碾压/特殊弹头杀死。
- 乘员逃生、死亡或随载具死亡的原版规则。
- OpenTopped 状态下武器、目标和乘员可见性。
- 心灵控制、工程师/特殊 House 归属变化等边界。
- E1 或 BFRT 在规则中被改容量、大小、OpenTopped 后的行为。

最终 stub 只按当前乘客数补到 4，并未读取类型的 `Passengers` 或 `SizeLimit`。如果 Mod
规则把 BFRT 容量改到小于 4，可能违反规则容量；这是和早期 DLL 原型不同的重要限制。
若要通用化，必须在机器码中重新加入容量和 Size 检查，而不是假定默认 BFRT 配置。

### 10.4 存读档

1. BFRT 满载后保存并读档。
2. 卸载部分后保存并读档。
3. BFRT 正处于移动、工厂出口或 OpenTopped 状态时保存并读档。
4. 确认乘客链、Transporter 反向指针、Owner 和对象注册均无损坏。

### 10.5 AI 和联机

- 观察 AI 生产 BFRT，确认同样补齐属于 AI House 的 E1。
- 双方使用**完全相同哈希**的输出 EXE 和规则文件。
- 测试双方、AI 同时生产、多辆连续生产、低内存/高单位数场景。
- 运行长局并检查是否出现 Reconnection Error、不同步或存档差异。

该逻辑使用确定性生产事件、原生 CreateObject 和 BFRT Owner，没有本地玩家过滤，也没有
系统时间、随机数或文件 I/O；设计上适合同步。但“设计上确定”不能替代实际联机测试，
特别是对象分配失败和不同客户端规则不一致会造成分支差异。

## 11. 常见错误、已否决方案与原因

### 11.1 在错误基线上继续叠加

旧产物 `gamemd_initmoney_bfrt.exe` 来自另一基线，仅用于早期方案。最终目标明确是
`gamemd_357_jump.exe`，因此专用脚本绑定其 SHA-256。不能把旧输出重命名冒充新输出，
也不能从未知修改版上追加 `.bfrt`。

### 11.2 假定一定存在 `.imny`

旧资金补丁新增 `.imny`，旧 BFRT 生成器可以使用其中空洞；当前基线没有该节。最终
方案新增独立 `.bfrt`，并检查节头空间与 overlay。盲找 `.imny` 会失败，盲写某个 EOF
地址则不会被 PE Loader 映射成可执行内存。

### 11.3 Hook 后不重放原始 CALL 或调用两次

`0x4FB64B` 覆盖的不是无关指令，而是 `CompletedProduction()`。不调用会破坏生产流程；
保留原 CALL 又在 Cave 中再调用会执行两次。正确做法是用 JMP 替换原 CALL，在 Cave 内
调用一次，再返回 `0x4FB650`。

### 11.4 用本地玩家过滤

DLL 日志可以只记录 `Owner == HouseClass::Player`，但游戏行为补丁不能这样做。联机各端的
“本地玩家”不同，会对同一生产事件创建不同对象，导致立即不同步。最终逻辑以 BFRT
自身 Owner 为准，对所有 House 一致执行。

### 11.5 手工分配/拼装 InfantryClass

游戏对象包含注册、vtable、类型、Owner、任务、地图、生命周期和序列化状态。只 malloc
并写几个字段一定不完整。必须通过 `InfantryTypeClass::CreateObject(owner)` 创建，再用原生
虚函数和乘客管理函数转入载具。

### 11.6 直接把新 E1 放进乘客链

若不先 `SetLocation` 和 `Remove()`，对象仍可能位于地图/逻辑集合，造成幽灵单位、重复
更新或序列化损坏。若不设置 `Transporter`，正反向关系不一致；若只写链表不更新计数，
卸载和 UI 也可能错误。因此使用原生 `AddPassenger`。

### 11.7 忽略调用约定和栈偏移变化

YR 游戏方法主要是 x86 `__thiscall`：ECX 是 this，参数在栈上。`push owner` 或
`push passenger` 后局部变量相对 ESP 的偏移会增加 4；最终机器码已经针对每次 push
调整。修改 stub 时应为每条指令画栈图，并确认 callee 是否清参数，不能机械复用前一行
的 `[esp+offset]`。

### 11.8 不保护 EFLAGS/寄存器

原函数在 Hook 后可能依赖现场寄存器或标志。仅保存 EAX/ECX 不够；最终使用
`pushfd/pushad` 和 `popad/popfd`。局部栈必须在 `popad` 前完整释放，否则所有恢复值错位。

### 11.9 只验证程序能启动

Loader 能装载并不证明新节、跳转、调用目标或旧内容正确。必须做 payload 字节比较、
rel32 解码、checksum 重算和原范围差异白名单审计，再进行游戏矩阵测试。

### 11.10 把早期原型当最终实现

早期 C++ 有日志、内存可读检查、容量/SizeLimit 判断和一种 AddPassenger 调用顺序；最终
324 字节裸 stub 为缩小依赖做了取舍。维护时应以 `build_stub()` 实际机器码为准，并将
行为差异列为限制，不能只阅读 README 或早期 DLL 代码。

## 12. 移植、维护和扩展规则

若换成其他 gamemd 版本或其他二进制组合，完整重做：

1. 记录新输入大小、SHA-256、时间戳、ImageBase、节表和 overlay。
2. 反汇编确认生产完成入口、入口寄存器和被覆盖的完整指令。
3. 重新确认 CompletedProduction、数组全局和乘客函数 VA。
4. 重新确认所有对象偏移和 vtable 槽，不能因“也是 YR 1.001”就假定相同。
5. 检查目标 Hook 区间是否已被 Ares、Phobos 或其他静态补丁覆盖。
6. 选择新节或经证明为空的已有节；验证节头空间、对齐和 overlay。
7. 更新输入哈希和原字节断言，而不是移除它们。
8. 重新生成、独立静态审计并跑完整游戏测试矩阵。

可扩展方向：

- 把目标运输类型、乘员类型和数量改为配置表，但裸 EXE 没有现成 INI 扩展框架。
- 加回 `Passengers` 容量和 `SizeLimit` 检查以适应 Mod 规则。
- 只对真正空载 BFRT 装固定编组，而非补差额。
- 为错误路径加入内存环形日志；联机正式版必须确保日志不影响逻辑分支。
- 将 `.bfrt` 改为 RX，并把可变数据拆到 RW 节；当前实现没有可变全局数据。

任何扩展都必须维持：各联机端相同输入产生相同对象创建顺序、相同 Owner、相同失败
分支，并且原生产函数仍恰好执行一次。

## 13. 文件职责和最终核对清单

```text
Ares\small_Ares\small_Ares.cpp
    早期 Syringe 诊断和 C++ 行为原型；不是最终独立 EXE 的运行依赖。

Ares\small_Ares\README.md
    记录生产事件、寄存器语义和 DLL 日志阶段结论。

Ares\small_Ares\TASK\auto_loading\patch_bfrt_autoload.py
    公共地址、PE 辅助函数、微型 x86 汇编器和 build_stub()；其 main 面向旧 .imny 基线。

Ares\small_Ares\TASK\auto_loading\patch_357_jump_bfrt_autoload.py
    最终基线专用生成器；校验 gamemd_357_jump.exe 并新增 .bfrt。

gamemd_357_jump.exe
    只读输入，必须保持 SHA-256 不变。

gamemd_357_jump_bfrt.exe
    最终独立运行输出。

skills\bfrt-autoload-standalone-exe-code-cave.md
    本技能文档。
```

交付前逐项确认：

- [ ] 输入路径和 SHA-256 正确且生成后不变。
- [ ] 两个 Python 脚本均能 `py_compile`。
- [ ] 输出是从输入重新生成，不是对旧输出叠加。
- [ ] `.bfrt` 唯一、边界有效、属性正确。
- [ ] Hook 原字节先验证，再被完整 5 字节 JMP 覆盖。
- [ ] JMP 目标和 stub 返回目标均正确。
- [ ] CompletedProduction 恰好调用一次。
- [ ] BFRT/E1 ID、Owner、对象偏移、vtable 槽和固定函数地址均重新核对。
- [ ] PE `NumberOfSections`、`SizeOfImage`、checksum 正确。
- [ ] 原文件范围无白名单外差异。
- [ ] 基本生产、补差额、卸载、出售、死亡、存读档测试通过。
- [ ] AI 和联机长局测试通过。
- [ ] 交付时明确标记未完成的运行时验证，绝不把静态验证写成游戏实测通过。
