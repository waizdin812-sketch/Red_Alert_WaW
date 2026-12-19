# 2026-10-29：步兵装弹调度、初始化和存档底层

本专题接续 `gamemd_infantry_findings_20261029.md`。样本 SHA-256 为 `0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`，含扩展节，结论只适用于当前文件。未写入 EXE、未运行完整游戏，也没有完整存档或联机回归。

## 1. 初始化链已闭合

Infantry 构造路径 `0x517B3F -> 0x517CC0`，虚表 `0x7EB058 +0x24` 也指向 `0x517CC0`。其末尾 `0x517D69–0x517D7A` 读取类型 `InitialAmmo(+0x680)`；只有值为 -1 才改用 `Ammo(+0x684)`，然后写入实例 `+0x2FC`。该尾段没有把非 -1 的输入钳制到容量。局部仿真确认：InitialAmmo=0 保持空弹，2 保持2，9/容量6仍为9，-2也原样写入。后两项只是边界行为，不是推荐配置。

通用构造器 `0x6F2CE7–0x6F2CF3` 将装弹计时开始值 `+0x1FC` 设为当前全局帧，将持续值 `+0x204` 设为0。即使补上逐帧调用，也不能默认首发等待已经设置；仿真中空弹、持续值0时，第一次直接调用 `0x6FB010` 当帧就补一发。因此需要明确创建空弹步兵的首轮装弹政策。

## 2. 更新入口与正常装弹仍需区分

当前 PE 的 Infantry 虚表 `+0x5C = 0x51BAB0`，主更新路径包含 `0x51BC9F -> 0x4DA530`，后者在 `0x4DA539 -> 0x6F9E50` 调共享 Techno 更新。原始 opcode 跨节 CFG 分别覆盖381、768、1687条指令，没有未解析跳转或截断。它们以及 `0x51B350` 的561条指令中没有直接调用 `0x6FB010/0x6FB080`，也没有直接使用 `+0x424` 的调用。

这仍是**指定函数本体的有界结果**：遍历不递归所有被调函数，间接调用的动态对象也没有穷尽，不能据此写成“任何步兵都绝不会自动装弹”。但它已经纠正了只把 `0x51BD52` 更新碎片当完整入口的问题。

Infantry 与 Techno 的虚表 `+0x424` 实际都指向 `0x6FB010`，所以通用装弹实现确实能通过步兵接口找到。存在该槽不等于正常帧循环会调它。REA/Ghidra 仍未自动识别 `0x51BAB0` 为函数；本专题以原始虚表和直接 CFG 补齐，没有伪称反编译成功。

## 3. 复用辅助函数的实际语义

使用真实 Infantry 虚表、真实 `+0x84 -> 0x6F3270 -> +0x88 -> 0x51FAF0` 类型获取链，局部 CPU 仿真确认：

Mark/重绘函数 `0x4D3780` 用桩返回成功，未执行真实重绘和占格副作用。内存流用例在同一对象地址写入并恢复，没有验证真实对象重建或地址变化后的指针重定位。

- `0x6FB080` 设置计时；空弹优先使用有效 EmptyReload，否则走 Reload 公式。
- `0x6FB010` 到期补一发，再设置后续计时；到容量后停止增加。
- ManualReload=0和1时，直接调用这些辅助函数所得结果相同，它们本身不执行该开关的政策判断。
- 仿真按帧100设置空弹等待25，124帧仍空，125帧补第一发，随后每10帧一发，到155帧满4发。计时由测试程序主动推进，不是运行中 Infantry 调度证据。

之前未命名的公式除数类型 `+0x3E4` 已由 loader `0x714179–0x714198` 与字符串 `0x843DB8` 确认为 **PipWrap**。因此普通计时公式是 `Reload + ReloadIncrement*q*q`，PipWrap=0时q=1，否则q为当前弹药/PipWrap的有符号整数商。该公式不能误写成每次增加 ReloadIncrement 发弹药。

ManualReload 的规则绑定完整窗口是 `0x713343–0x71336B`：字符串 `0x844138`，实际写回发生在 `0x713366`。Unit 发射包装 `0x7413F5–0x741401` 先检查该开关再启动计时，是具体可参考的政策位置；不能据此假设 Infantry 发射包装也做了同样处理。

## 4. 受伤也能触发装弹计时

护盾专题核验的路径为 Infantry `+0x16C = 0x517FA0 -> 0x4D7330 -> 0x701900`。在 `0x701ADB` 之后，类型 `DamageReducesReadiness(+0x6B1)` 非零时进入弹药修改支路：按传入伤害、类型 Strength、ReadinessReductionMultiplier 和弹药容量计算，写实例 `+0x2FC`，负值被置0，随后在 `0x701B62` 调 `0x6FB080`。精确浮点转换和所有前置免伤条件未在本专题做穷尽仿真。

规则名由当前 EXE 直接绑定：`0x7148B8–0x7148CC` / `0x843A28` 是 DamageReducesReadiness；`0x7148D5–0x7148EB` / `0x843A08` 是 ReadinessReductionMultiplier。这证明步兵受伤路径可以到计时辅助函数，**不能把它替代为正常逐帧自动装弹已经成立的证据**。新增装弹策略还必须定义受伤是否重置等待、能否和射击重置叠加。

## 5. 原有存档底层包含现有字段，但完整读档尚未验证

保存链：Infantry虚表 `+0x18 -> 0x521B00 -> 0x4DB690 -> 0x70C250 -> 0x65AC40 -> 0x410320`。

读取链：Infantry虚表 `+0x14 -> 0x521960 -> 0x4DB3C0 -> 0x70BF50 -> 0x65AB80 -> 当前扩展0xC32670 -> 0x5F5E80 -> 0x410380`。各层另有指针修复、移动器恢复和扩展数据处理，不能跳过。

`0x410320` 先写4字节对象标识，再调用对象 `+0x30` 取得大小并把整个对象交给 IStream Write。当前 Infantry `+0x30 = 0x5232F0` 返回 **0x6F0字节**。`0x410380` 对应读取这块数据，并保留读前的 `+0x1C`。因此 Ammo、ReloadTimer、当前盖特阶段、部署序列等现有标量位于原有对象块保存范围。

合成内存流测试执行真实 `0x410320/0x410380` 和真实 Infantry Size 槽，成功往返恢复 `+0x140/+0x144/+0x1FC/+0x200/+0x204/+0x2FC/+0x6C4/+0x6D4`。测试仅替代 IStream 和地址重定位登记；**没有执行完整上述外层读档链，也没有读写实际游戏存档**。不能据此宣称新补丁存档兼容，更不能假设新分配的外部状态自动包含在0x6F0块里。

## 6. 纯 EXE 实施设计及未完成项

### 2026-11-11 间接槽位补查

当前PE重新读取Infantry虚表：+410为6FB740，+420为6F4EB0，+424才是6FB010。共享更新6FA946调用+410，不能因邻近装弹槽就将其解释为装弹调度。6FA958的+5C调用以实例+2D0所指对象为this，不是当前Infantry本体的直接递归更新；该对象身份仍未完整恢复。

新增两个直接CFG分别416、151条指令，均无截断及未解析跳转；没有直接调用6FB010/6FB080或调用+424。它们含其他虚调用与外部函数，故这里只排除这两个函数本体中的直接装弹入口，不能外推为整个间接调用闭包不存在装弹。证据：`gamemd_infantry_reload_indirect_slots_20261111.json`、`gamemd_infantry_reload_indirect_callees_20261111.json`。

旧反汇编另见736689通过+424调用、736D3E直接调用6FB010，两处属于Unit相关区域，不能把这些调用直接嫁接为Infantry现有调度证据；仍需按当前类型布局和正常更新路径核验。本次没有新增装弹补丁或实机验证。

可以优先复用现有 Ammo 和 ReloadTimer，而不是新增同义字段。需要在 Infantry 有效模拟tick处单次调度补弹，在发射成功后按明确策略重设等待，并处理 InitialAmmo=0、无限弹药、ManualReload、受伤重设计时、特殊Fraidycat回填的交互。不能简单给所有步兵开启Fraidycat，也不能只补一个逐帧call就声称行为完整。

当前没有功能补丁。先完成剩余间接调度审计，再做独立样本的EXE内代码段/跳转方案；完整游戏必须覆盖开火耗尽、暂停/速度变化、装载与卸载、死亡、读档和双端联机一致性。继承对象的现有字节保存范围只降低新增状态需求，不代替这些验证。

## 证据与复现

`tools/validate_infantry_reload_followup.py` 的10个局部用例全部通过，记录为 `gamemd_infantry_reload_followup_emulation_20261029.json`。集中 Ghidra 导出 `gamemd_infantry_followup_dispatch_ghidra_20261029.txt` 的14个函数/3434条指令已与PE字节逐条匹配，但其中一些函数仍因跨节跳转碎片化；不能把记录数称为完整函数覆盖。

最终来源以 `gamemd_infantry_reload_followup_audit_20261029.json` 的精确文件/组件白名单为准。探索文件 `reload_update_followup` 中从 `0x701B10` 开始的walk未对齐，必须排除；已从真实受伤入口 `0x701900` 重新导出，该CFG仍明确保留 `0x702049` 的未解析间接分支。`reload_dispatch_followup` 的 `0x51BA00` 窗口、`reload_rawstream_followup` 的 `0x6F2BEF` 窗口也不作语义证据。保留这些文件用于追溯，不以它们的解码支持结论。

```powershell
conda run -n waw2 python tools/validate_infantry_reload_followup.py --output doc/reload_followup_recheck_new.json
conda run -n waw2 python tools/audit_infantry_reload_followup.py --output doc/reload_followup_audit_new.json
```
