# gamemd.exe 步兵逆向阶段总结与暂停交接

## 2026-11-13 目标恢复续作记录

当前长期目标处于 active，并未暂停。旧文档以下“暂停/未经恢复授权不继续”的文字仅描述更早时点，不覆盖本次用户恢复任务。最高优先级 4CA458 事故调查继续并行，步兵专题仍按完整目标推进。

REA-Clean/Ghidra 当前已由本轮 CLI 临时环境打通：项目内 `rea-clean` 包版本 6.5.0，JDK 21 位于 `D:\Application\REA-Infantry\jdk-21\PFiles64\Eclipse Adoptium\jdk-21.0.12.101-hotspot`，Ghidra 12.1.4 位于 `D:\Application\REA-Infantry\ghidra_12.1.4_PUBLIC`。运行方式是在 `rea-clean` 目录进程级设置 `GHIDRA_INSTALL_DIR`、`JAVA_HOME` 和 Java `bin` 到 PATH，再调用 `node scripts/rea.mjs function <absolute gamemd.exe> <VA> --provider ghidra --format json`。当前 MCP server 是另一个版本 `rea-agents@6.7.0`，其 Ghidra provider 仍未配置；本轮没有修改用户配置，也没有混用 Evidence。每次 CLI 函数请求都创建临时 Ghidra 工程并重做完整自动分析，冷启动约 1–2 分钟；后续可改用一份受控 Ghidra 脚本批量导出多个目标函数，避免重复导入，但要保留 Evidence 来源和函数覆盖。

本轮 Ghidra Evidence：`ev_1d67e6d614e1c4f86711bf4fcdd969b334d985898d5b3436970021a64ffc945d` (`0x5200B0`)，`ev_67ec944f6497e98b9594408e1dd577d29f0e036e775f1833683f1fc7ad81f960` (`0x51BD52`)，`ev_d50ceeaa1148f6fd7898f9c434738e81afdd593e30559c30ff0d9327d4a0ff2c` (`0xC2ABB0`)；详细反编译与限制见 [`gamemd_infantry_fire_reload_chain_20261111.md`](gamemd_infantry_fire_reload_chain_20261111.md)。关键增量：当前 PE 的 `0x51BD4C` 被 EXE 内扩展节长跳转 detour 到 `0xC2ABB0`；配置键 `WholeBib` 加载到配置对象 `+0x179B`，该标志选择原更新片段或扩展更新副本。`0x5200B0` 的计时/空弹回填在原更新片段中先于 `0x5206B0` 射击更新执行；它不等同于通用 Reload，也不能外推到未修改原版 EXE。继续追踪配置默认值/实际值、扩展分支、`+0x6D4` 写入来源和 Infantry 子类虚槽，再返回其余步兵功能专题。

> **恢复记录（2026-10-29）**：用户已将目标恢复为 active，后文“暂停/不继续”描述的是此前交接时点。新进展与纠错见 [2026-10-29 专题报告](gamemd_infantry_findings_20261029.md)：扣弹和空弹检查链已取得直接字节证据，300 计时回填的 Fraidycat/Fearless 条件已绑定规则名；部署与卧倒状态已区分，部署移动第一道阻断已定位。41 项局部 CPU 仿真通过。整体目标尚未完成，不将这些局部结果视为已实装补丁。

本段以下历史记录形成于用户曾要求暂停分析的时点；该暂停后来已撤销，当前整体目标为 active。本文记录的发现和证据边界仍可参考，但不得据旧暂停指令停止当前工作；各功能未交付实机验证补丁的限制仍然有效。

## 目标和实现约束

研究步兵盖特、部署后移动、护盾特效、装弹、飞行反隐、多武器切换、捡枪及其他扩展。最终功能写入 gamemd.exe，不依赖 Ares、Phobos 或其他 DLL。外部工程代码和 yrpp4ida.h 只能辅助定位、理解布局，不能证明当前 EXE 的行为。ziyouqi/zizouqi 内历史模型产物必须独立复核。

## 样本身份与关键发现

- 样本：仓库根目录 gamemd.exe。SHA-256：`0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`。
- 反汇编文本：`Ares/small_Ares/gamemd.disasm.txt`。其既有记录哈希为 `aad0ff0fefdef251c9e17e52332e3a403f4eada59b9c8fb40f4587699cd9b214`，恢复时需重新核对。
- 当前 EXE 存在额外代码节，包括 `.lyd`。`0x70DEC0` 直接跳向 `.lyd` 中的 `0xC31A00`。因此不能把当前样本全部逻辑归于官方原版；补丁来源和完整原版差异尚未确认。
- 本轮工作读取了样本，没有向 EXE 写入功能补丁，也没有完成实机、存档或联机验证。

## 功能进展

| 功能 | 当前证据 | 仍未证明 |
|---|---|---|
| 盖特 | 类型 loader 窗口 `0x714016–0x714111` 读取标志和阶段数组；Unit 火控窗口有阶段推进调用 | Infantry 是否进入相同辅助链、只改规则是否可用 |
| 部署后移动 | `0x51AB5C` 附近涉及目的地、locomotor 和动作接口 | 真正阻止移动的条件、移动后动画/占格/射击的一致性 |
| 护盾 | 布局参考有 ForceShielded，样本存在相关字符串线索 | 步兵护盾额外 HP、伤害分流、特效、保存和同步生命周期 |
| 装弹 | `0x51BF0B -> 0x5200B0`；条件满足时 `type+0x684 -> instance+0x2FC` | 完整 Reload/EmptyReload/ManualReload 语义与实机行为 |
| 飞行反隐 | 当前 Infantry 虚表传感器槽连接范围更新函数 | 飞行状态调用条件、隐形筛选放行 |
| 多武器 | 目标/武器候选选择路径存在；Infantry 有独立选择与射击虚函数 | 玩家主动多槽切换、三把以上武器、HUD 和同步 |
| 捡枪 | 未建立可核验的地面武器拾取生命周期 | 掉落物、拾取、换枪、销毁、保存与同步的完整链 |

## 最后取得的具体调用证据

### 步兵火控和装弹

Infantry 更新窗口 `0x51BF59` 直接调用 `0x5206B0`。该火控窗口通过虚表 `+0x2E4` 选择候选，`+0x3C0` 检查射击条件，`0x5209F5` 通过 `+0x3CC` 调用射击路径。帧门控涉及 `+0xF8`、`+0x68D` 与类型序列数据；各字段完整语义不能仅靠名称猜测。

直接读取当前 EXE 的 Infantry 虚表 `0x7EB058` 得到：

| 槽 | 目标 |
|---|---|
| `+0x88` | `0x51FAF0` |
| `+0x2E4` | `0x5218E0` |
| `+0x3C0` | `0x51C8B0` |
| `+0x3CC` | `0x51DF60` |
| `+0x3F4` | `0x70E1A0` |
| `+0x3F8` | `0x70E140` |
| `+0x4E8` | `0x4DE7B0` |
| `+0x4EC` | `0x4DE940` |

`0x51DF60` 的直接解码显示，它调用 `0x6FDD50`，检查返回结果、对象状态、类型字节 `+0xEBF` 和实例弹药 `+0x2FC`；条件满足时在 `0x51DFAA` 把 `+0x6D4` 写成 `0x12C`（300）。而 `0x5200B0` 对 `+0x6D4` 有条件递减，并在其归零、弹药为零且虚表 `+0x2AC` 判定通过时回填弹药。尚未追到可靠的扣弹结论；也不能把这一特殊标志控制的计时路径直接称为通用 Reload。最后这段解码输出保留于会话，尚未单独形成完整机器码证据文件。

### EXE 内盖特扩展窗口

`0x70DEC0 -> 0xC31A00`。目标代码先比较当前值与阈值，低于阈值返回 `0x70DEC8`；否则经类型接口读取 `[type+0xA90]` 指向对象的 `+0xEB` 字节。该条件为真时清零实例 `+0x144`、`+0x140` 及局部值，执行武器/音频相关调用后跳回 `0x70DEEB`。这支持“条件性阶段重置”的解释，但条件字段尚未命名，不能断言就是 IsCyclicGattling。原始字节和 Capstone 解码见 `gamemd_gattling_lyd_probe.json`；其中末尾 NOP 是截取窗口填充，不应当成有效业务代码规模。

## 必须保留的纠错记录

1. 曾把 `0x736DF0–0x737140` 整段称为共享 Techno 火控、推断 Infantry 最终进入它。该推断已撤回：该段直接使用 Unit 类型偏移 `+0x6C4`，直接调用来自 `0x7365E1`；Infantry 类型偏移是 `+0x6C0`，其 `+0x6C4` 是序列字段。共享辅助函数不意味着整个派生类函数可共享。
2. 曾仅凭布局和阶段字段存在，把盖特步兵可行性表述得过强。当前没有实机支持证据，也未证明仅改 INI 可用。
3. 曾手改 byte-check 计数 21 为 32，没有重新生成对应地址记录；已恢复为 21。此前 61 条统计不成立。现有九份摘要合计 50 条记录，可能重复。汇总脚本只检查已保存摘要，不重新核验 EXE，不能称为完整重新验证。
4. `verify_disasm_bytes.py --address` 会过滤地址，但没有保证请求地址全部存在；此前请求 13 个地址只得到 11 条。因此零 mismatch 不代表地址覆盖完整。它也可能只校验多行指令首行字节。恢复时应先改进缺失地址报告与完整字节覆盖。
5. 虚表探针曾越过 Techno 的有效表边界读 `+0x4E8/+0x4EC`，得到零或普通数据。这些数值不能当作有效 Techno 虚函数槽；Infantry/Foot/Unit 范围须各自核实。
6. 主报告有历史累积段落，部分旧断言仍未逐处替换。阅读时应以最新纠正及原始机器码为准，不能把全文当作已清理的最终结论。

## 工具和操作经验

- 本项目按 red-alert-waw 技能要求使用 `conda run -n waw2` 执行 Python、pip 和测试。此前部分命令使用系统 Python，不应作为可复现环境标准。
- 使用 rg 按精确地址提取大反汇编文件，避免 PowerShell Get-Content 全量加载；PowerShell 以 `login:false` 执行可避开本机 profile 执行策略噪声。中文文件用明确 UTF-8 读写，不能从乱码误判文件为空。
- PE RVA 必须按节表映射 raw offset；保存样本哈希、原始字节、VA、解码器信息和入口边界。Capstone 线性解码不自动证明代码可达或函数边界。
- REA 6.7.0 CLI 曾可运行；Ghidra/Java 未配置，Rizin 调用曾报 ERR_REA_WINDOWS_NATIVE。rea-clean 记录为 6.5.0 源码参考，不与 6.7.0 runtime 混用。暂停前未重新诊断全部 provider。
- 过去 Ghidra 下载存在残包。最后目录观察中 BIT9232.tmp 显示完整预分配长度，也不能证明下载完成；必须检查实际作业状态、ZIP CRC 和来源，不能凭文件大小认定可用。
- 用户软件目录为 `D:\Application`，本任务工具目录为 `D:\Application\REA-Infantry`。

## 主要材料索引

- `gamemd_infantry_reverse_engineering.md`：历史主报告，含旧断言与纠正。
- `gamemd_infantry_feature_matrix.json`、`../tools/export_infantry_feature_matrix.py`：功能状态及生成器，状态不代表运行验证。
- `gamemd_infantry_vtable_probe.json`：当前 PE 虚表读取结果，类名来自布局参考。
- `gamemd_gattling_lyd_probe.json`：EXE 内阶段重置跳转窗口的字节和解码。
- `gamemd_infantry_evidence_audit.json`、各 `*bytecheck.json`：历史字节摘要和汇总，覆盖限制见上文。
- `../tools/verify_disasm_bytes.py`、`../tools/audit_infantry_evidence.py`：核对与摘要汇总工具。
- `../Ares/small_Ares/yrpp4ida.h`：布局参考，不是当前样本伪代码。

## 当前待办

先核对样本和工具状态，建立可重放、会报缺失地址的证据导出工具。优先闭合 `Infantry 更新 -> 射击 -> 扣弹 -> 计时 -> 回填`，识别 `+0xEBF` 的实际加载语义；随后追踪盖特辅助函数与现有 `.lyd` 补丁，区分样本扩展和原版实现。传感器、部署移动、护盾、多武器与捡枪继续按完整调用链、保存/同步和实机行为逐项核实。未经恢复授权不继续这些分析。
