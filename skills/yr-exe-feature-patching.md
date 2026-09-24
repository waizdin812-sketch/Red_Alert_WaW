# 从新功能到启动器可选注入：`gamemd.exe` 补丁工作流

这份文档是本项目为 Yuri's Revenge/NPSE `gamemd.exe` 开发“可选功能补丁”的操作手册。目标是把一个已经在 `Ares/small_Ares/small_Ares.cpp` 中由 DLL 验证过的功能，迁移成不依赖 DLL 的静态 PE 补丁，并让 `WAWlauncher.py` 在启动游戏前按需检测和写入。

## 先理解三层实现

一项功能通常要经过三种形态：

1. **DLL 原型（`small_Ares.cpp`）**：通过 Syringe/Ares Hook 进入游戏，验证高层行为、游戏对象布局、函数地址和调用约定。这里适合快速迭代，但代码运行在 DLL 地址空间，不能直接当作裸 EXE 机器码。
2. **TASK 静态补丁（`Ares/small_Ares/TASK/<feature>/`）**：Python 读取 PE，校验目标字节，生成 x86 payload，追加一个可执行节，再把原位置改成 `JMP`。payload 必须自包含，不能引用 DLL 的 C++ 全局变量、CRT 或不可验证的重定位地址。
3. **启动器集成（`launcher_lib/core/gamemd_patch.py` 和游戏窗口）**：在启动命令前检查某项补丁的指纹；缺失时原子改写 `gamemd.exe`，写入后重新检测；成功才继续启动。

`Ares/small_Ares/TASK/build_combined_exe.py` 是离线组合器：先应用启动器的跳过菜单修改，再按给定顺序调用各 TASK 的内存构建函数。它适合生成测试/发布的融合 EXE；启动器端则适合用户只选择部分功能。

## 第一步：从需求到 DLL 原型

先在 `small_Ares.cpp` 中把功能写成最小可验证 Hook：

- 明确目标版本。当前代码使用 PE 时间戳 `0x3BDF544E`，地址主要针对 NPSE 357/359 变体；地址不是通用的原版 YR 地址。
- 记录 Hook VA、覆盖长度、原始机器码、继续执行地址、对象字段偏移、函数 ABI（`__thiscall`、`__cdecl`、`__stdcall`）和所需全局地址。
- 保留版本和内存安全检查。例如当前代码用 `VirtualQuery` 检查对象/目标页；Rules INI 通过 `CCINIClass::INI_Rules`（`0x00887048`）和显式 `__thiscall` 函数指针读取。
- 先验证行为，再验证边界：新局、读档、AI/玩家过滤、失败路径、重复触发和 Hook 覆盖的原始指令只执行一次。

`small_Ares.cpp` 只能作为“语义和逆向证据”的来源。DLL 的栈、寄存器保存方式、导入函数和地址空间不能逐行搬到静态桩。

## 第二步：把功能拆成静态 payload

每个功能目录至少应包含一个可复用的 `patch_*.py`，建议结构参考 `TASK/randomset/patch_randomset.py` 和 `TASK/ini_auto_loading/patch_bfrt_autoload.py`：

- 常量：`HOOK_VA`、`EXPECTED_HOOK`、继续地址、IAT 地址、节名和节属性。
- 一个小型 x86 emitter：负责相对跳转、相对调用、标签回填和绝对地址回填。
- `build_stub(stub_va)`：输入新节在内存中的 VA，返回完全链接好的 bytes。
- 只使用目标 EXE 已有的导入表。比如 `randomset` 通过现有 KERNEL32 IAT 的 `LoadLibraryA`、`GetProcAddress`、`GetModuleFileNameA` 找到 INI API，不新增导入目录。
- payload 入口保存被覆盖代码需要的寄存器/标志，执行功能后发出原始指令，再跳回继续地址。

静态桩必须避免：C/C++ CRT、DLL 全局状态、未验证的函数指针、硬编码当前 payload 位置、覆盖未完整的 x86 指令、以及没有版本校验的“盲写”。配置字符串和临时状态应放在新节内部；多次调用时必须明确是否每次读取、缓存还是一次性初始化。

## 第三步：编写独立 TASK 脚本和 PE 安全检查

独立脚本应做到“输入源 EXE，输出新 EXE”，不原地覆盖源文件。最低安全检查如下：

1. 校验 `MZ`/`PE\0\0`、PE32、时间戳或关键代码签名。
2. 把 VA 转为文件偏移；不要把 VA 直接当文件偏移。
3. 校验 Hook 位置的完整原始字节；如果已经是目标跳转，应识别为已安装或拒绝重复安装。
4. 拒绝已有同名节、节表没有空槽、存在 overlay、payload 超过预期大小的输入。
5. 新节按 `SectionAlignment`/`FileAlignment` 对齐，设置可执行/可读属性，更新节数和 `SizeOfImage`。
6. 用 `rel32 = stub_va - (hook_va + 5)` 写入 `E9 rel32`，并把被覆盖的原始指令放回桩尾部。
7. 重算 PE checksum；先写 `<output>.tmp`，成功后 `os.replace`。
8. 输出 SHA-256、payload 大小和补丁状态，方便实测记录。

`TASK/ini_auto_loading/patch_init_auto_load_log.py`、`patch_bfrt_autoload.py` 展示了同一功能的日志版和无日志版；日志不能代替行为验收。`TASK/auto_loading/` 中的旧脚本是实验/基线，迁移时先确认它们的输入哈希和实际成功版本。

## 第四步：加入 `build_combined_exe.py`

组合器的约定是：

```python
FEATURES = {
    "ini_auto_loading": _append_ini_autoload,
    "randomset": _append_randomset,
}
```

新增功能时新增一个 `_append_<name>(data)`，并把它注册到 `FEATURES`。该函数必须在内存中修改同一个 `bytearray`，不能自行读写文件。组合器会：

- 先调用 `_apply_jump(data)`，确保基础跳过菜单修改先完成；
- 按 `--features` 的顺序追加功能，因此功能之间共享最新 PE 布局；
- 拒绝未知名和重复名；
- 最终校验 Hook 已变成 `E9`，并校验 PE checksum；
- 只在所有步骤成功后原子替换输出。

示例：

```bat
python Ares\small_Ares\TASK\build_combined_exe.py gamemd_359.exe gamemd_359_rng.exe --features randomset
python Ares\small_Ares\TASK\build_combined_exe.py gamemd_359.exe gamemd_359_all.exe --features ini_auto_loading randomset
```

不要把“组合器能生成文件”当成完成标准；必须用目标版本实际启动游戏并验证功能。

## 第五步：在启动器实现按需注入

启动器集成分为三部分。

### 1. 检测函数

在 `launcher_lib/core/gamemd_patch.py` 为功能提供幂等检测，例如 `is_deterministic_rng_version()`：读取 Hook 字节，解出 `E9` 目标，确认目标落在预期节内，并检查 payload marker（`RSRNGSTAT`）。只检查一个 `E9` 往往不够，因为其他补丁也可能占用同一位置。

### 2. 应用函数

提供 `apply_<feature>_patch(exe_path)`，返回统一字典：`success`、`message`、`patches_applied`。应用函数应复用 TASK 的常量和 `build_stub`，或把同一算法安全地移入共享模块，避免 DLL、离线脚本和启动器出现三套不同机器码。流程应是读取→完整校验→构造新节→临时文件→替换→再次验证。

当前已有：`apply_skip_patch()`（固定文件偏移修改）和 `apply_deterministic_rng_patch()`（追加 `.rsrng` 节）。

### 3. 启动前编排和可选配置

在 `ensure_game_patches()` 中只处理用户启用的功能：

```python
required = ["skip_menu"]
if user_config.get("deterministic_rng", False):
    required.append("deterministic_rng")
```

逐项检测，收集缺失项，按顺序应用，全部成功后再次检测并保存配置。任何一项失败都必须阻止启动，并写入明确日志。单人窗口和多人窗口目前都在启动前调用 `ensure_jump_patched()`；新增功能应接入它们共同使用的编排层，而不是只改某一个窗口。

注意：`launcher_lib/core/gamemd_patch.py` 当前文件后半段重复定义了 `ensure_game_patches()` 和 `ensure_jump_patched()`；Python 实际采用后面的定义，前面的弹窗交互版本会被覆盖。修改前应先合并成一个明确版本，否则文档或配置看似支持“可选/询问”，实际可能是静默强制写入。

## 第六步：验证矩阵

每个新功能至少记录以下结果：

- 未打补丁的原始 EXE：原始字节和文件哈希；
- 已打补丁 EXE：节名、Hook 跳转目标、marker、checksum 和新哈希；
- 重复运行检测/应用：应报告已存在且不追加第二个节；
- 不兼容版本或改过原始字节：应拒绝且源文件哈希不变；
- 功能行为：新局、读档、玩家/AI、配置开关、异常输入；
- 启动器路径：关闭功能时不写入，开启功能时只写入该功能，失败时不启动游戏。

静态 Python 检查只能证明 PE 和跳转结构正确；DLL 实测成功只能证明高层语义可行。最终验收必须是启动器实际改写后的 `gamemd.exe` 直接运行验证，并保留日志、哈希和测试配置。

## 新功能清单模板

提交一个新功能时，建议在对应 TASK 目录的 README 或结果记录中填写：

```text
功能名：
DLL 原型文件和 Hook：
目标 gamemd 版本/时间戳：
原始字节、覆盖长度、继续地址：
对象偏移和函数 ABI：
TASK 脚本与新节名：
payload marker：
离线组合器 feature 名：
启动器检测/应用函数：
配置键和默认值：
行为验收结果：
不兼容版本拒绝结果：
```

遵循这条链路，后续功能就能从“DLL 中看起来有效”逐步变成“可审查、可重复、可选择注入的独立 EXE 补丁”。
