# 目标字段写入证据（2026-10-31）

本次从实测虚方法0x6FCDB0进入扩展路径，识别出普通目标写入0xC2B2F6：MOV [ESI+0x2B4],EDI；紧接0xC2B2FC读取同字段。该写入已在双端原生网络Attack事件内实际记录，不再仅凭调用参数推定最终目标。

静态来源mission-setters-20261031.txt（既有Ghidra只读导出）与mission-setter-walk-20261031.json（匹配EXE SHA的直接控制流遍历）。Ghidra没有识别0x741970为函数，目标setter BODY也未包含所有扩展，不能只读反编译结果断言无字段写入。遍历不进入call目标；其零issues不表示所有虚调用已解析。

扩展中另有0xC2B2EE把ECX写入同字段（前面读取目标+0x11C，且存在类型条件），以及0xC2B348清零目标字段。这里尚未证明这些分支会在真实RE中导致分歧；当前只采普通0xC2B2F6写入。输入目标与最终目标可能不同，因此保留旧值、寄存器待写值、指令后实际值和setter返回时最终值四层证据，不将最终变化归咎于刚才这一次store。

re_mission_probe.py逐字节校验两个六字节窗口；re_mission_probe.js只在已记录的网络target调用上下文且接收对象一致时采集，带event_seq、call_seq、before_seq、线程、帧、候选对象ID/vtable。指针按每端本地关联，跨端比较候选ID及空值状态。只用于隔离network fixture；仍缺完整对象代际身份，部分指针读取有观测成本，不能视作生产可用。

真实capture-8206e2cafdac，re-network-target-store-20261031.json：共同0–1260共1261帧CRC一致，无原生异常、清理与输入恢复通过。严格校验re-network-target-store-validated-20261031.json确认双方六条命令中，每条都有target调用入口→store前→store后→target调用返回的完整同帧同线程链。首条frame72：接收对象候选1098429，旧目标为空，EDI及实际写入为机场候选1098436，返回时仍为该机场。两端六条归一化链一致。

validate_re_mission_transitions的--require-target-store是显式加强门槛；旧记录不回填为有store。缺失/重复、错误地址/偏移、错误线程/事件/对象身份、寄存器待写值与指令后值不符均拒绝。若返回前又改变目标则记录final_changed_after_store而不是伪造未执行store。回归测试覆盖这些拒绝条件。

尚未完成：重定向/清空分支的实际分歧证据、目标生命周期、destination具体写入、真正网络Enter/停机、将任意实战中的首次字段分叉归因到上游分支并通过修复/反事实确认根因。当前是可验证的命令→调用→指令写入链基线，不是已找到历史RE根因。
