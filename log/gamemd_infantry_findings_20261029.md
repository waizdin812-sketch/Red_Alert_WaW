# 2026-10-29：步兵扣弹、装弹边界与部署移动入口

> **后续专题已完成同日追加**：盖特阶段选择见 [`gamemd_infantry_gatling_followup_20261029.md`](gamemd_infantry_gatling_followup_20261029.md)；部署移动后续状态见 [`gamemd_infantry_movement_followup_20261029.md`](gamemd_infantry_movement_followup_20261029.md)；装弹初始化、辅助函数、受伤触发和原始存档块见 [`gamemd_infantry_reload_followup_20261029.md`](gamemd_infantry_reload_followup_20261029.md)；铁幕/ForceShield与真正可消耗护盾边界见 [`gamemd_infantry_shield_followup_20261029.md`](gamemd_infantry_shield_followup_20261029.md)；JumpJet传感器缺口见 [`gamemd_flight_sensors_followup_20261029.md`](gamemd_flight_sensors_followup_20261029.md)。这些专题提高了证据覆盖，但仍没有生成补丁或完成实机、存档、联机验证。

本次是在用户恢复长期目标后继续分析。整体任务仍为进行中；本报告只完成其中的弹药与移动入口证据推进，未生成游戏功能补丁。其他功能（盖特、护盾、飞行反隐、多武器、捡枪及更多扩展）的完整审计仍待继续。

## 2026-11-13 工具链恢复与装弹路径增量

此前“REA/Ghidra 未配置”的记录已过时。本轮实际通过 `rea-clean/scripts/rea.mjs`（REA-Clean 6.5.0）与 Ghidra 12.1.4、Java 21 对当前样本完成三次只读函数分析；环境变量在进程级设置，没有改动 REA 客户端注册。Ghidra/JDK 的实际路径和 provider 检查记录见本轮交接文档。当前会话 MCP 仍指向 `rea-agents@6.7.0`，Ghidra provider 未配置；CLI 6.5.0 与 MCP 6.7.0 不可混用 Evidence/cache。首次 CLI 分析耗时约数分钟，完整 PE 自动分析会扫到扩展区数据并产生错误流告警，必须检查函数范围、原始字节和 limitations。

REA Evidence：`ev_1d67e6d614e1c4f86711bf4fcdd969b334d985898d5b3436970021a64ffc945d` (`0x5200B0`)，`ev_67ec944f6497e98b9594408e1dd577d29f0e036e775f1833683f1fc7ad81f960` (`0x51BD52`)，`ev_d50ceeaa1148f6fd7898f9c434738e81afdd593e30559c30ff0d9327d4a0ff2c` (`0xC2ABB0`)；详细结果与边界见 [`gamemd_infantry_fire_reload_chain_20261111.md`](gamemd_infantry_fire_reload_chain_20261111.md)。主要新增结论：`0x51BD4C` 被当前 EXE 内扩展节长跳转覆盖至 `0xC2ABB0`；扩展配置对象 `+0x179B` 由配置键 `WholeBib` 决定，选择回到原更新片段或执行扩展副本。`0x5200B0` 在原更新片段中先于射击更新运行并处理一个计时/空弹回填状态，但不能因此称为通用 Reload。当前 PE 扩展内容不能外推为官方未修改原版行为。

## 样本与证据层级

- 当前仓库根目录 `gamemd.exe`：5,570,560 字节；SHA-256 `0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`；ImageBase `0x400000`。本轮结束前再次复核该哈希，EXE 未改写。
- 样本包含 `.lyd` 等扩展节。结论针对这个 EXE，不能自动归为官方未修改原版的能力。最终实施仍遵守仅改 EXE、不依赖外部扩展 DLL 的约束。
- REA CLI 的实际 package 为 6.7.0；Ghidra 为 12.1.4；本地 `rea-clean` 为 6.5.0 源码。本轮利用其 `src/cli/coreBinaryCommands.ts` 和 `bridge/ghidra/ReaGhidraBridge.java` 核对地址选择及边界限制，未把源码版本说成正在运行的分析器。
- Ghidra 数据库位于 `%TEMP%\GhidraInfantryProbe\InfantryProbe`。`0x51DF60` 在上一轮依虚表指针手动创建过函数。本轮 `TraceInfantryEvidence.java` 只读导出现有数据库，使用 `-noanalysis -readOnly`，不重新划定函数。
- `export_infantry_pe_evidence.py` 直接映射当前 PE 文件字节，用 Capstone 解码。CFG 遍历跟随直接跳转，调用只记录并假定会返回，不证明条件组合可满足、接口返回值或实机可达性。
- `validate_infantry_ammo_emulation.py` 用 Unicorn 执行原始机器码片段和人工构造的对象；明确列出被替代的接口。41/41 用例通过，属于局部 CPU 仿真，不是完整游戏运行测试。
- `audit_infantry_20261029.py` 最后重新读取当前 PE，逐条复核本轮 JSON 的窗口、字符串、虚表、CFG 指令及两批 Ghidra 导出；核对 **22,051 个不同的文件映像字节地址**，零失败。还检查 CFG 无指令重叠、后继均存在、记录数与完成标记一致。该数字只是本轮选定证据覆盖，不是整个步兵实现的完成比例；结果见 `gamemd_infantry_pass_audit_20261029.json`。

## 一、已经定位的扣弹与空弹检查

### 发射与扣弹链

```text
Infantry 更新片段 0x51BF59 -> 0x5206B0
  -> 0x5209F5：虚表 +0x3CC
  -> 当前 Infantry 虚表 0x7EB058 +0x3CC = 0x51DF60
  -> 0x51DF77：call 0x6FDD50
  -> 通用发射路径（含 EXE 内扩展跳转）
  -> 0x6FF65A：虚表 +0x390
  -> 当前 Infantry 虚表 +0x390 = 0x70D670
  -> Ammo > 0 时减 1，写回实例 +0x2FC
```

`0x70D670–0x70D681` 的六条指令读取 `[ECX+0x2FC]`，有符号值小于等于 0 时直接返回；否则减一后写回。Infantry、Techno、Unit 的对应虚表槽在当前 PE 中均指向该地址。仿真验证输入 `-1/0/1/5` 分别得到 `-1/0/0/4`。这证明本样本已有可供步兵使用的扣弹入口，不需要先新增弹药计数字段。

CFG 从 `0x6FDD50` 遍历得到 2,166 个指令地址，包含 `0x6FF65A`，未遇到未解析的间接跳转或遍历上限。**这不是 2,166 个已执行指令，也不证明每次射击一定走到扣弹点**：较早返回、武器特殊分支、调用是否返回和动态对象状态仍需完整游戏验证。

### 空弹拦截链

`0x5206B0` 经 Infantry 虚表 `+0x3C0 = 0x51C8B0` 检查射击条件。`0x51C9A7` 直接调用 `0x6FC0B0`；其直接控制流覆盖 `0x6FCA0D`，该处判断 `instance+0x2FC == 0`，成立时在 `0x6FCA1A` 返回非零结果 1。Infantry 包装函数在 `0x51C9B2` 对非零结果直接走返回路径；火控只有结果为 0 才走发射调用。

局部仿真验证零弹走拒绝分支，`-1` 和 `1` 通过这一处判断。它们仍会受其他射击条件限制，不能把“通过弹药检查”写成“保证能射击”。

证据：`gamemd_infantry_fire_cfg_20261029.json`、`gamemd_infantry_ammo_gates_cfg_20261029.json`、`gamemd_infantry_canfire_cfg_20261029.json`、`gamemd_infantry_ammo_movement_emulation_20261029.json`。

## 二、300 计时回填不是通用 Reload 证明

直接从 EXE 规则字符串及加载调用得到以下映射：

| 字段 | 样本中的名称 | 直接证据 |
|---|---|---|
| type `+0x680` | InitialAmmo | `0x71474A–0x714760`，字符串 `0x843AEC` |
| type `+0x684` | Ammo | `0x714766–0x71477A`，字符串 `0x81BBE0` |
| type `+0x698` | Reload | `0x71486A–0x71487E`，字符串 `0x843A5C` |
| type `+0x69C` | EmptyReload | `0x714884–0x714898`，字符串 `0x843A50` |
| type `+0x6A0` | ReloadIncrement | `0x71489E–0x7148B2`，字符串 `0x843A40` |
| InfantryType `+0xEBC` | Fearless | `0x524460–0x52447A`，字符串 `0x8259D4` |
| InfantryType `+0xEBF` | Fraidycat | `0x524480–0x52449A`，字符串 `0x8259C8` |

`0x51DF60` 先调用发射流程；只有返回值非零、实例 `+0x81 == 0`、`Fraidycat != 0` 且弹药已为 0 时，才在 `0x51DFAA` 把实例 `+0x6D4` 设为 300。具体返回对象和所有成功/失败分支仍未完整验证。

`0x5200B0` 对 `+0x6D4` 的处理为：

1. 进入时计数必须大于 0；`Fearless == 0` 才递减。
2. 递减后为 0，且弹药为 0，才调用虚表 `+0x2AC`。
3. 当前槽目标 `0x701120` 通过虚表 `+0x3F4` 取得指针，检查指针及其首个 DWORD 非零。
4. 判定通过时，把 type `Ammo(+0x684)` 整体写回实例弹药。

`+0x6D4` 还控制卧倒/起身及慌乱移动的相关分支，布局参考称其为 `PanicDurationLeft`。可直接确认的是递减与共享用途；300 的实际经过时间不能在没有帧调度/游戏速度实测时换算为固定秒数。此回填点本身不检查 Fraidycat，因此其他路径若设置了该计数也可能触发回填，不能反过来说“只有 Fraidycat 永远能回填”。

仿真验证：计数 1、空弹、非 Fearless、接口判定真时回满；计数初始 0 不进入回填；Fearless 会阻止此处递减；接口判定假或弹药非零时不回填。发射包装测试用桩替代了 `0x6FDD50`，不把测试桩视为真实射击成功证据。

### 通用逐发装弹辅助函数

`0x6FB010` 读取容量与实例弹药，检查 `+0x1FC/+0x204` 计时状态，到期后只增加 **1 发**，然后调用 `0x6FB080` 重设计时。`0x6FB080` 在空弹且 EmptyReload 不为 -1 时用 EmptyReload；其他路径计算 `Reload + ReloadIncrement * q * q`，其中类型 `+0x3E4 == 0` 时 `q=1`，否则 `q=Ammo / [type+0x3E4]`（有符号整数除法）。`+0x3E4` 的规则名称本轮未证明。

这两个函数存在不等于 Infantry 默认每帧调用它们。当前核验到 Unit 路径 `0x736D3E -> 0x6FB010`、Unit 发射包装 `0x741401 -> 0x6FB080`；本轮分析的 Infantry 发射和 `0x5200B0` 直接流中没有这些调用。需要继续审计完整 Infantry/Foot/Techno 更新调度及间接槽，才能最终确认常规自动 Reload 覆盖范围。

**纯 EXE 方案方向（设计推论，尚未实施）**：保留现有扣弹与零弹限制，在 Infantry 成功发射/逐帧更新处接入正确的计时辅助逻辑；处理 ManualReload、空弹恢复、无限弹药与计时字段的存档。不要通过给所有步兵加 Fraidycat 来冒充通用装弹，它还改变其他行为。

## 三、部署与卧倒必须分开

旧报告把 `instance+0x6DB` 当作部署标志，并把 `0x51AC16` 附近动作 7 当作部署迁移。这不准确，应以以下证据纠正：

- Infantry `+0x558` 指向 `0x51D6F0`。动画选择尾部对动作 5 写 `+0x6DB=1`，对动作 7 或 27 写 0。
- FireUp、FireProne、SecondaryFire、SecondaryProne 字符串分别在 `0x5246BE–0x52473A` 加载到类型 `+0xE40/+0xE44/+0xE48/+0xE4C`。`0x52094C` 后用 `+0x6DB` 选择站立/卧倒射击帧；这与布局参考 `Crawling` 相互印证。
- 实际部署谓词虚表 `+0x554 = 0x5228D0` 检查类型 `Deployer(+0xEC8)` 与动画状态 `+0x6C4` 是否属于 `27,28,29,30`。Deployer 名称由 `0x524606–0x524620` 和字符串 `0x825928` 绑定。
- `+0x674` 在这些路径中被当作 COM 风格 locomotor 接口指针使用；旧“目的地指针”标签不应继续引用。`+0x5A4` 才是布局参考中的 Destination；完整对象字段归属仍按调用证据逐项复核。

### 已找到的移动阻断入口

Infantry 虚表 `+0x480 = 0x51AA40`。在最前面的 `0x51AA49–0x51AA7E`：先取所属玩家对象，调用 `0x50B730`；若返回真，再比较动画状态 27–30，匹配即跳到 `0x51B1D7` 返回。它绕过最后的 `0x51B1D2 -> 0x4D94B0` 目的地设置调用。

`0x50B730` 的字节显示它根据全局 `0xA8B238`、玩家字段 `+0x1EC/+0x1ED` 返回布尔值。本轮保留字段语义未知，不笼统说所有玩家/AI 都经过相同阻断。八个新增仿真用例用显式桩提供该布尔值：真时状态 27–30 提前返回；假时状态 28 放行第一关；状态 31、5、8 均不被这一关拦截。放行只表示到达 `0x51AA84`，不证明随后能够移动。

**纯 EXE 方案方向（设计推论，尚未实施）**：这里是部署移动需要处理的一个明确入口；还必须追踪 locomotor、占格、路线执行、部署动画持续与火控姿态，才能设计保持部署的移动方式。单改 `+0x6DB` 会碰到卧倒逻辑，不能解决此问题。

证据：`gamemd_infantry_posture_loader_20261029.json`、`gamemd_infantry_deployer_loader_20261029.json`、`gamemd_infantry_movement_dispatch_20261029.json`、`gamemd_infantry_movement_cfg_20261029.json`、`gamemd_infantry_capacity_movement_gate_20261029.json`。

## 四、REA/Ghidra 的实际限制与修正方法

1. 本轮 REA `decompile --file-offset=0x11c8b0 --provider ghidra` 正确映射为 VA `0x51C8B0`，但因自动分析没有函数定义而返回错误；完整响应保存在 `gamemd_infantry_canfire_rea_20261029.json`。它是失败诊断，不是成功的伪代码 Evidence ID。没有在同样输入上重复重跑。
2. 直接查看 `rea-clean` 的 selector 源码确认，裸 `0x...` 未匹配函数时可回退为文件偏移。显式 `--file-offset` 解决坐标歧义，但不会自动创建未识别函数。该源码是 6.5.0 版本参考；当前 6.7.0 的实际错误输出才是本轮行为证据。
3. Ghidra 把 `0x6FDFA8` 的原始 `E9` 跳转标为 `UNCONDITIONAL_CALL`，把通用发射拆成多个函数。直接字节确认它是 JMP 到 `0xC2C2AA`，随后走 `0xC2BB33/0xC2BB3E`，在 `0xC2BB54` JMP 回 `0x6FDFAD`；后面还有其他扩展跳转。故只看 `0x6FDD50..0x6FDFAC` 的伪代码会漏掉扣弹阶段。
4. 同理，`0x51BD52` 的 Ghidra 边界以跨节调用和未初始化寄存器为特征，更宜称“更新片段”，不能当作已验证的完整 Infantry Update 原始函数签名。
5. 已采用原始 opcode 驱动的有界 CFG 遍历，跨扩展跳转取证；未修改数据库来强行拼凑满意的函数。CFG 完整性仍受显式假设约束。
6. Ghidra 两批导出分别为 10 个函数/1,577 条指令记录和 7 个函数/1,215 条。对应文件字节比较均为零 mismatch。记录可能跨文件重复，不能相加后称为独立覆盖的全部步兵代码。

## 五、复现与后续范围

工具：`tools/TraceInfantryEvidence.java`、`tools/export_infantry_pe_evidence.py`、`tools/validate_infantry_ammo_emulation.py`。Python 均通过 `conda run -n waw2` 执行。输出工具拒绝覆盖已有证据；复现请使用新文件名。

```powershell
conda run -n waw2 python tools/export_infantry_pe_evidence.py --walk 0x6FDD50 --walk 0x70D670 --slot 0x7EB058:0x390 --output doc/infantry_recheck_new.json
conda run -n waw2 python tools/validate_infantry_ammo_emulation.py --output doc/infantry_emulation_recheck_new.json
```

Ghidra 从现有临时工程导出时，配置现有 Java/Ghidra 路径后使用 `-process gamemd.exe -noanalysis -readOnly -scriptPath <仓库>\tools -postScript TraceInfantryEvidence.java <新输出路径> <显式VA列表>`。对新导入必须重新记录自动分析与手动函数创建过程；当前工程已有定义不代表新导入也会识别到。

后续必须保留完整目标：

- 装弹：补全正常 Infantry 更新调度、初始弹药与存档路径，确认是否存在间接调用的常规自动重装，再设计与实测 EXE 内接入。
- 部署移动：审计上述第一道阻断后的路径、部署命令、实际运动与动画保持。
- 盖特：追 Infantry 选择与推进，区分 Unit 专属调用；当前不能保证仅配 INI 即可。
- 飞行反隐：追 JumpJet 运动时传感器更新与隐形目标放行。
- 护盾：伤害分流、独立容量、特效、生命周期及存档同步。
- 多武器：原生 Infantry 武器选择、超过两槽的空间、玩家输入与联机事件。
- 捡枪/更多扩展：对象生命周期、拾取与销毁、武器状态、保存/同步，逐项建立当前 EXE 证据。

没有完整实机、保存/读取及联机回归之前，不能把局部静态链或仿真成功提升为“所有功能已经实现”。
