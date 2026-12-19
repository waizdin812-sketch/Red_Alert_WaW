from pathlib import Path
p=Path('docs/RE/RE采集覆盖与gamemd逆向结论_20261114.md')
s=p.read_text(encoding='utf-8')
s=s.replace('| 网络与调度 | 默认关闭 | 无 | 本地构造、发送/接收、延迟、调度和执行时序 |','| 网络与调度 | 0x64B9B3 序列化路径默认记录改帧前事件、计划帧与玩家号、队列转移结果；派发入口补充实际数组槽 | 校验事件头改写与 OutList → DoList 转移，查找后续同内容/同槽候选 | 真实 socket 收发、远端确认、其它序列化/接收路径、完整队列代际与唯一命令身份 |')
s=s.replace('加入通用入队后当前默认为 73 个；基础仍为 34 个。出队转移实验另有 3 个窗口，当前默认关闭，不能计入玩家覆盖。','加入通用入队后为 73 个；实际触发并通过双端验收的序列化转移再加 3 个，当前默认为 76 个，基础仍为 34 个。原始复制的另一条路径仍为 opt-in 实验，不计入默认覆盖。')
p.write_text(s,encoding='utf-8')
p=Path('docs/RE/1108/analysis/采集覆盖缺口_操作与生产.md')
s=p.read_text(encoding='utf-8').replace('当前默认组合为 73 个审计窗口；出队转移的 3 个实验窗口默认关闭，不算玩家覆盖。','当前默认组合为 76 个审计窗口，含已通过真实双端验收的序列化转移 3 个窗口；另一条原始复制转移路径仍为 opt-in 实验。')
s=s.replace('4 组精确指令窗口','5 组精确指令窗口')
s+='''

## 2026-11-14 后续：调度改帧与转移采集

实际指令表明，序列化路径会将事件帧重写为计划帧、玩家号改为本地 house、executed 清除低位，然后复制到 DoList 并移除 OutList 首项。若只把入队时的原始头与派发头做精确比较，会漏掉这些正常改写后的候选。

现默认在 0x64B9B3（计划帧已计算、原始头未改写）记录 before，在 0x64BD4B 或 0x64BDA7 记录实际结果。校验计数/头尾回绕、完整 111 字节改写及目标槽；目标 DoList 满时只记录改写与阻塞，不宣称转移。派发入口补充 event_storage（DoList/MegaMissionList、槽号、队列头尾和计数），便于进一步核对本地槽。槽会复用，内容/时间/槽一致仍不证明唯一身份或网络送达。

真实双端序列化实验 `log/re_pair_transfer_serialized_regression90_20261114.json`：90 秒，4,499 个共同 CRC 全同；client0 206 组、client1 173 组转移全部通过校验，无 dropped/probe_errors/注入器访问异常。之后当前默认路径单独回归 `log/re_pair_default_transfer_regression90_20261114.json`：4,344 个共同 CRC 全同，两端 199/166 组转移，生产验收通过。它们是同机双进程受控输入，不能替代自然 UI、多机和性能验证。

早期转移版本分别在 0x649F5B 和移位后的 0x649F63 附近 trampoline 出现访问异常，失败记录保留在 `log/re_pair_queue_transfer_regression60_20261114.json`、`log/re_pair_transfer_straight_regression90_20261114.json`。换成 Frida 任意指令的 function 回调后，90 秒回归无异常；具体 Frida/注入器内部机制尚未证明，不能只说“hook 安装成功”或“原生夹具通过”就安全。所有生产中部点也统一采用指令回调；仅真实函数入口使用 onEnter/onLeave。
'''
p.write_text(s,encoding='utf-8')
p=Path('docs/RE/1108/analysis/现有RE采集审计与工厂追踪方案.md')
s=p.read_text(encoding='utf-8').replace('共 73 个字节审计窗口。出队转移仍为默认关闭的实验。','加入已验收的序列化转移后共 76 个字节审计窗口；另一条原始复制转移路径仍仅限 opt-in 实验。')
p.write_text(s,encoding='utf-8')
