# 范围伤害与机场 RE 候选链（2026-10-28）

## 当前证据与边界

用户提供“带溅射武器攻击停有飞机的机场可能更容易 RE”的不确定线索。以下发现绑定 EXE359 SHA256 `0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`，尚无真实 RE→首个分叉→修复反转闭环。

`MapClass::DamageArea` 名称和 fastcall 六参数由本地 YRpp/MapClass.h 提供候选语义：ECX=坐标指针、EDX=伤害，栈+4/+8/+12/+16=来源对象、弹头、影响矿石标记、来源阵营。当前字节确认入口保存 ECX/EDX、EBP+0xC 用作弹头、EBP+8 用作来源对象、EBP+0x14 用作阵营，RET 0x10 清理四个栈参数。

Ghidra 旧数据库只把 `0x489280` 的入口和结束块归成函数；`0x4892DD JMP 0xC2B9E2` 被错误显示成调用语义，不能直接采用其伪代码。只读导出 `docs/area-damage-ghidra.txt` 有45条指令，全部与当前文件匹配。`tools/audit_area_damage.py` 按机器码直接分支跟踪得到1456条指令、当前遍历未发现未解析跳转；调用体不展开，间接调用目标不确定，这不表示完整行为覆盖。

## 已确认的路径

- `0x4899DA` 开始处理已收集的列表；`0x4899F1..0x4899FE` 按索引读取元素，元素[0]为目标 ESI、[+4]为距离 EDI。多个虚调用及状态过滤后，检查 `[ESI+0x6C]>0`、`[ESI+0x74]!=0`、`[ESI+0x81]==0` 和距离上限。
- `0x489AB6 CALL [EDX+0x16C]` 对 ECX=ESI 传递七个伤害参数；返回地址 `0x489ABC`。若目标运行时虚表对应 Building/Aircraft，则可到前轮确认的 `0x442230`/`0x4165C0`。虚表目标和对象身份仍需运行时采样，不能把静态候选当作实际执行。
- 建筑内部连带伤害调用 `0x4425EE` 的返回地址为 `0x4425F4`。可用真实 caller 和 damage 父上下文区分这条调用与范围伤害循环，但尚未追踪所有来源和对象生命周期。
- 空中候选遍历前，`0x4893BA` 已跳入 `0xC2BD22`，后者可到 `0xC2EF5D`。当前原始条件为：弹头字节+0x128为0时，signed EAX < impact.z 才进入 `0x4893C3`；否则若DWORD+0x1E4为0，由字节+0x129决定；不为0则按32位相加后的signed(EAX+字段)<=impact.z决定。另一路为 `0x48955E`。EAX来自此前地形 helper 返回，尚未证明每种地图/桥梁状态的语义。
- `0x4893C3..0x489555` 调用 `0x412B40`/`0x4137A0` 获取候选并继续状态/距离过滤；进入此路径不等于一定伤到停放飞机。

本地 Ares 源码的 DamageAirThreshold/MaxAffect 仅为语义线索：当前 EXE 的 `0x4899DA` 并没有相应源码 hook 的文件内 JMP，不能据源码宣称当前已启用去重或排序机制。运行时 DLL 可能另改代码，仍需独立验证。

## 新采集与验证

`--damage` 现在启用 profile `359-rng-crc-events-v12-area-damage`，新增 area-enter/leave、线程内 parent_area_seq、触发范围伤害的 damage_seq、坐标及六参数。Building/Aircraft 入口与 RNG 携带 area_seq，离线分析还原范围调用祖先；允许伤害内部再触发范围伤害，不把本端序号当同步攻击 ID。入口字节在任何 hook 写入之前统一预检。

原生 fixture `docs/re-probe-runtime-area-verified.json`：41条记录，4对伤害、1对范围调用，0 dropped/errors；真实 fastcall 包装执行范围→建筑→飞机→范围 RNG，另有范围外的普通 RNG 伤害链。原始输出通过 load_case 校验。递归范围调用与错误关联有离线测试，尚无原生递归范围 fixture。

`tools/verify_area_air_branch.py` 对当前两个扩展代码块执行288组 Unicorn 原始字节验证，涵盖两标记、阈值与高度边界及有符号溢出压力输入；结果 `docs/area-air-branch-validation.json`。仅验证分支语义，停止在遍历前，不是实际游戏或 RE 复现。

真实兼容性检查首次失败：复用的 gated3 副本 Gate DLL SHA `43ea063a57ed8d0e8666fb579fe43c40f7c18412f936e70a44d43523748ebb95` 只有旧 Ready/Release，没有 Accepted/Expired 字符串；新版控制器无法获得确认，采集0条。超时后手动终止已核验路径与创建时间的自有游戏，脚本回收完所有自有进程。失败证据保留 `docs/re-probe-game-area-v12.json`，不是成功挂钩验证。

测试工具已支持复用隔离单人目录且使用唯一采集子目录；重建当前 gate 前备份旧 DLL，避免复用过期握手；增加独立的 seconds+15 秒自有游戏清理 watchdog，防同步 Frida RPC 不响应 stop_event。真实复测结果另见 `docs/re-probe-game-area-v12-current-gate.json`，必须读取其实际 status，不能仅因存在文件认为通过。主启动器仍未集成新模式。

复测实际结果：`simulation-frames-observed-no-crc`，运行第0..153帧，共44606条记录，0 dropped/errors，native release_acknowledged=true、timeout_observed=false，无Syringe异常，自有进程全部回收。原始目录 `D:/wenjian/moxing/qt5/waw-re-validation-20261027-gated3/capture-ae1c4d099c87`；`tools/validate_re_capture.py` 对实际日志运行 load_case 校验，issues=[]，结果 `docs/re-probe-game-area-v12-trace-validation.json`。该次仅单人无操作，area-enter/damage-enter均0、无CRC，因此不是范围伤害实际触发验证，也不证明多端因果链完整。138项针对性回归通过。

另纠正前轮文档：当时 RE_Capture.cmd 尚未转发可选参数，本轮才实际增加第6参数 `--damage`。Python worker API 上轮已可用。

下一步仍是实际分支出口、候选遍历顺序、同次攻击身份和对象生命周期；随后在同种子双端用有/无停机、AOE/非AOE、致命/非致命攻击对照。历史 ZIP 只提供假设，不补回未采集的因果链。
