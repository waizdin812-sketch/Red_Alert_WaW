# Small Ares 开局资金 Hook 集成技能

## 目标

在 Yuri's Revenge 1.001 的 `gamemd.exe` 中，通过稳定的逻辑帧入口
`0x0055AFB3`，将每局第 0 个逻辑帧的玩家初始资金设置为 `10`。

本技能记录两阶段实现：

1. 先使用 Syringe v2 编写并验证 `small_Ares.dll` 中的
   `SmallAres_SetInitialMoney`。
2. 再将同一功能转换为独立的 x86 Code Cave 补丁，生成
   `gamemd_initmoney.exe`，使功能不再依赖 Syringe 注入 DLL。

## 适用版本与前置条件

该实现只针对当前工作区中的 Yuri's Revenge 1.001 Win32 版本。脚本使用
PE 时间戳 `0x3BDF544E` 识别目标版本，并校验 Hook 点原始机器码，因此不能
直接用于其他版本、不同补丁版本或重新链接的可执行文件。

相关目录：

```text
D:\wenjian\moxing\qt5\Red_Alert_WaW\Ares\small_Ares\small_Ares.cpp
D:\wenjian\moxing\qt5\Red_Alert_WaW\Ares\small_Ares\README.md
D:\wenjian\moxing\qt5\Red_Alert_WaW\Ares\small_Ares\patch_money10.py
D:\wenjian\moxing\qt5\Red_Alert_WaW\gamemd.exe
```

构建 DLL 需要 Visual Studio 2022、Win32 MSBuild 和 v143 工具集。当前项目
使用静态运行库 `/MT`，关闭异常和安全检查，以匹配小型 Syringe 插件的构建
约定。

## 关键逆向结论

### Hook 位置

`0x0055AFB3` 是 `LogicClass::Update` 的逻辑帧入口，所有相关战场模式都会
经过这里。该地址覆盖 6 字节，原始指令为：

```asm
0055AFB3  8B 15 40 CD AB 00    mov edx, dword ptr [00ABCD40]
```

这是一条完整的 6 字节指令，不能只覆盖其中一部分。执行自定义逻辑后必须
回放这 6 字节，并继续到 `0x0055AFB9`。

此前调查过的 `0x00531413` 属于特定加载画面绘制路径，不是通用开局入口，
因此没有采用它。

### 全局地址与对象偏移

```text
HouseClass::Player 指针全局地址   0x00A83D4C
Unsorted::CurrentFrame 全局地址   0x00A8ED84
玩家资金字段偏移                 0x30C
目标资金                         10
```

资金地址的来源是 `launcher_lib/utils/jizhiduqu3.py` 中已验证的关系：

```text
gamemd 基址 + 0x683D4C -> HouseClass::Player
HouseClass::Player + 0x30C -> Money
```

这里使用的是固定加载基址 `0x00400000` 的绝对地址形式，符合该版本关闭
ASLR 的 Win32 EXE 特征。

## 第一阶段：实现 Syringe DLL

### Hook 入口

在 `small_Ares.cpp` 中声明：

```cpp
SYRINGE_HOOK(SmallAres_SetInitialMoney)
{
    ...
    return 0;
}

DECLARE_HOOK(0x55AFB3, SmallAres_SetInitialMoney, 6);
```

返回 `0` 让 Syringe 执行 trampoline，并继续原始代码。DLL 的握手函数检查
PE 时间戳 `0x3BDF544E`，避免误加载到不兼容的游戏版本。

### 为什么选择逻辑帧第 0 帧

实验日志首先验证了 `0x55AFB3` 的调用规律：每个逻辑帧触发一次，且新局首帧
的 `CurrentFrame` 为 `0`。在该时机：

- `HouseClass::Player` 已经有效；
- 资金已经初始化，观察值为 `50000`；
- 后续游戏逻辑不会再覆盖这个初始值；
- 非零帧开始的读档可以被排除。

因此功能条件不是“进入某个菜单”或“调用一次初始化函数”，而是：

```text
CurrentFrame == 0 && Player != nullptr && armed
```

### 每局一次的门控逻辑

DLL 中使用静态变量：

```cpp
static bool armed = true;
```

逻辑如下：

1. `CurrentFrame != 0`：将 `armed` 重新设为 `true`，然后返回。
2. `CurrentFrame == 0` 且 `armed == false`：不重复修改，直接返回。
3. 玩家指针为空：不执行，保留 `armed == true`，等待同一局后续首帧调用。
4. 目标资金地址不可写：不执行，保留 `armed == true`。
5. 写入成功后，将 `armed` 设为 `false`。

这种设计可以覆盖返回菜单重新开局、重开任务和遭遇战等路径；只有离开过
第 0 帧后才会重新武装。以非零帧开始的存档不会因为读档动作被改成 `10`。

### 写入安全与诊断

写入前通过 `VirtualQuery` 检查目标地址所在区域：必须是已提交内存，并且保护
属性为可写或可执行可写，同时排除 `PAGE_GUARD` 和 `PAGE_NOACCESS`。

每次实际写入追加一行 `small_ares_hook.log`：

```text
[SmallAres] SetInitialMoney frame=0 player=... money=50000 -> 10
```

日志的价值是验证调用次数、玩家地址、修改前后的金额。正式验证时应删除旧日志，
再启动新局，确认新局只产生一条记录。

### DLL 构建

在目录中运行：

```bat
cd /d D:\wenjian\moxing\qt5\Red_Alert_WaW\Ares\small_Ares
build.bat
```

Release Win32 产物为：

```text
bin\Release\small_Ares.dll
```

该 DLL 阶段的目标是验证逻辑，不要求最终部署时继续使用 Syringe。游戏和
`Syringe.exe` 持有 DLL 文件锁时，不能直接替换根目录中的 DLL；应先关闭进程。

## 第二阶段：集成到 gamemd.exe

### 转换原则

DLL Hook 能调用 C++、`VirtualQuery`、`fopen_s` 和 `fprintf`，但独立 EXE 的
代码洞不能依赖 DLL 导出、Syringe trampoline 或 C 运行库初始化。转换后的代码
必须是自包含的 x86 机器码，只使用已知绝对地址和基本指令。

因此 EXE 版本保留核心行为，但不写 `small_ares_hook.log`。它通过新增节中的
单字节状态代替 DLL 的静态 `armed` 变量。

### PE 新增节

`patch_money10.py` 使用标准 PE32 结构直接修改副本：

1. 读取 `gamemd.exe`，验证 `MZ`、`PE\\0\\0`、PE32 和时间戳。
2. 通过节表把虚拟地址转换为文件偏移。
3. 检查 `0x55AFB3` 的 6 字节仍为预期原始机器码。
4. 在现有节表空白区域追加 `.imny` 节头。
5. 将代码洞写入新增节，并设置节属性 `0xE0000020`：代码、可执行、可读、
   可写。
6. 将入口改为 5 字节 near jump 加 1 个 `NOP`，正好占满原 6 字节。
7. 更新节数量、镜像大小和 PE 校验和，输出新文件。

当前生成结果：

```text
.imny RVA/VA       0x84A000 / 0x00C4A000
代码洞大小         69 bytes
文件原始节大小     0x1000 bytes
armed 标志地址     0x00C4A044
Hook 返回地址      0x0055AFB9
```

### 机器码控制流

新增代码的等价伪汇编如下：

```asm
pushfd
push eax
mov  eax, [00A8ED84]       ; CurrentFrame
test eax, eax
jz   frame_zero

mov  byte ptr [armed], 1   ; 非零帧重新武装
jmp  restore

frame_zero:
cmp  byte ptr [armed], 0
je   restore
mov  eax, [00A83D4C]       ; HouseClass::Player
test eax, eax
jz   restore
mov  dword ptr [eax+30C], 10
mov  byte ptr [armed], 0

restore:
pop  eax
popfd
mov  edx, [00ABCD40]       ; 回放被覆盖的原指令
jmp  0055AFB9

armed:
db   1
```

入口跳转的形式为：

```asm
0055AFB3  E9 <relative displacement> 90
```

相对跳转和所有短跳位移都由 Python 脚本根据实际新增节 VA 回填，不能把某次
构建输出中的位移常量硬编码到其他 EXE。

### 生成命令

```bat
cd /d D:\wenjian\moxing\qt5\Red_Alert_WaW
python Ares\small_Ares\patch_money10.py
```

输出：

```text
D:\wenjian\moxing\qt5\Red_Alert_WaW\gamemd_initmoney.exe
```

脚本是幂等于源文件的：它每次从原始 `gamemd.exe` 读取并生成输出，不会在已经
打过补丁的输出文件上继续追加节。若输入已包含 `.imny`，脚本会主动报错。

## 验证流程

### 静态验证

至少检查：

```bat
dumpbin /headers gamemd_initmoney.exe
dumpbin /rawdata /section:.imny gamemd_initmoney.exe
```

应确认：

- 文件类型为 PE32 executable image；
- 镜像基址仍为 `0x00400000`；
- `.imny` 存在且包含 Execute/Read/Write 属性；
- Hook 点是跳转指令，不是半条原始指令；
- 代码洞包含 `CurrentFrame`、`Player`、`+0x30C`、`10`；
- 代码洞末尾回放 `8B 15 40 CD AB 00` 并跳回 `0x0055AFB9`；
- `.imny` 末尾的 `armed` 初值为 `1`；
- PE 校验和已更新。

本次生成的输出 SHA-256 为：

```text
B54DB97F7ECF7B7C6B07F2064B9FD938E95CCF83C12F90BE725C94B8DAB9A2B1
```

源 `gamemd.exe` 的 SHA-256 为：

```text
D33A5271B0B79EF6B3FF8160458E23E9A4346E075811970695497C12700C4E8F
```

生成前后应确认源文件哈希不变。

### 游戏内验证

建议按以下顺序验证：

1. 删除旧的 `small_ares_hook.log`，避免把 DLL 阶段日志误认为 EXE 结果。
2. 使用 `gamemd_initmoney.exe` 启动新战局，确认玩家资金为 `10`。
3. 等待多个逻辑帧，确认资金不会在后续帧重复初始化。
4. 返回菜单并重新开局，确认新局再次为 `10`。
5. 重开任务、开始遭遇战，确认各自都能执行一次。
6. 保存后推进若干帧，再读档，确认不会把存档中的非初始资金改为 `10`。

DLL 阶段则应通过 `small_ares_hook.log` 检查每局恰好一条
`frame=0` 记录；EXE 阶段没有该日志，资金显示和实际游戏行为是主要验证依据。

## 常见错误与排查

### 覆盖长度错误

Hook 长度必须覆盖完整指令。`0x55AFB3` 的长度是 `6`，若使用 `5` 会留下
半条 `mov` 指令，导致控制流损坏。

### 忘记回放原始指令

跳到代码洞后不能只执行资金写入再返回。必须执行：

```asm
mov edx, dword ptr [00ABCD40]
```

否则原函数后续使用的 `EDX` 状态会丢失。

### 把 DLL 逻辑原样复制到代码洞

`VirtualQuery`、文件日志、Syringe 宏和 C++ 静态变量都不应直接放入 EXE
代码洞。独立补丁使用新增节内的 `armed` 字节，所有跳转由脚本回填。

### 用错误的入口地址

加载画面路径、单一模式初始化路径和逻辑帧入口的覆盖范围不同。应优先用日志
或断点确认调用频率，并确认新局首帧确实为 `CurrentFrame == 0`。

### 文件被锁定

如果 `gamemd.exe`、`Syringe.exe` 或相关启动器正在运行，替换 DLL/EXE 可能
失败。关闭游戏进程后再部署；不要在验证期间覆盖原始 `gamemd.exe`。

## 变更清单

本次过程涉及：

- `Ares/small_Ares/small_Ares.cpp`：Syringe DLL Hook 与首帧门控；
- `Ares/small_Ares/README.md`：DLL 功能、地址和构建说明；
- `Ares/small_Ares/patch_money10.py`：PE Code Cave 生成器；
- `gamemd_initmoney.exe`：从原始 `gamemd.exe` 生成的独立补丁版本；
- `skills/small-ares-initial-money-to-exe.md`：本技能文档。

部署时应保留原始 EXE 备份，并将补丁 EXE 作为独立文件使用。任何更换
`gamemd.exe` 版本的操作都必须重新进行时间戳、原始字节和游戏内行为验证。