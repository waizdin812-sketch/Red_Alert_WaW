# 2026-11-08：旧大厅、Syringe 与先失步后 IE 的证据

## 用户确认的旧路径

旧方式为双击 YURI.exe，再使用 gamemd.exe 内置联机大厅。不能把 FixedSpawnLauncher 或旧版 CnCNet-Spawner DLL 当成用户过去实际使用的路径。当前 yuri.lcf 中 RUN = . gamemd.exe，与用户描述一致；尚未动态跟踪旧入口的完整加载模块和内存补丁。

## 可以确认的结论

确认的是 3 个压缩包中 5 次 IE 的直接原因：FactoryClass::GetCRC 的诊断输出在 Factory.Object 为零时仍取虚表，004CA458 的 MOV EDX,[ECX] 访问零地址。尚未查明最初导致不同玩家状态 CRC 不一致的原因，不能称整个 RE/IE 问题已彻底找到根因。

空 Factory.Object 在正常完成生产、取消或对象失效路径均合法；空值本身不能证明队列损坏。当前没有证据把首次失步归因于 Shift 批量购买、外部连点器或未配置 AutoLoad 的自动装载补丁；这不等于排除所有间接影响。

## 先后顺序的进一步实证

check_launch_path.py 重新读取原始 zip，5 份 except 均记录：

- EIP=004CA458、ECX=00000000，现场指令与当前 EXE 对齐。
- ESP+8 位置为 0064FFCC，对应 0064FFC9 调用工厂虚函数 GetCRC 后的返回地址。
- 更深层栈中为 0064CCBF，对应 0064CCBA CALL 0064DEA0 后的返回地址。

结合 factory_ghidra.txt 的当前 EXE 控制流：

1. 0064C380 处理 FrameInfo，并比较本地帧 CRC 与对端 CRC。
2. CRC 不相等的分支进入 0064CC61；非 MP 同步调试分支在 0064CCBA 调用 0064DEA0 写 SYNC 报告。
3. 报告枚举工厂，0064FFC9 调用 GetCRC。
4. 004CA458 因 Object 为空触发访问异常。
5. 正常情况下报告返回后，才在 0064CD0C 调用 005D3490 显示同步错误。

这不是只根据截图或文件时间猜先后；两个相互吻合的返回地址、现场指令、寄存器与静态控制流共同支持“先检测到失步，随后诊断报告过程发生 IE”。这也不是“同一玩家先看见 RE 弹窗，再看见 IE”：出错端可能在 RE 弹窗出现前就 IE。原始栈仍不是带类型的完整动态调用追踪，但这里的两层返回地址与实际故障指令一致。

## 为什么换启动方式后才观察到混合 RE/IE：尚未定论

新方式不只换启动 EXE：当前启动器命令为 Syringe.exe "gamemd.exe" -SPAWN -LOG；根目录 Syringe 日志明确识别 CnCNet-Spawner-NP2.dll 并声明 164 个 hooks。Spawner 的源码显示它初始化会话、从配置设置对局并替换部分网络发送/接收入口。与用户描述的游戏内置大厅有实质差异。

当前 NP2 DLL 原始 .syhks00 表中没有针对 004CA430..004CA572 或 0064DEA0..00650A88 的声明 hook。此检查不等于排除间接影响，也不覆盖所有运行时动态补丁。源码中的 TopLevelExceptionHandler 特判几个其它 EIP，没有 004CA458；当前 Syringe 源码对普通访问异常记录后返回 DBG_EXCEPTION_NOT_HANDLED，并没有把一次 CRC 不一致主动转换为这里的空指针异常。源码证据不能冒充发生故障时 DLL/Syringe 的完整二进制一致性证明。

Ares 源码已有 4CA437 的修复，跳到 4CA501 绕过危险日志；本次现场仍执行危险指令。目录里有 Ares 源码不代表旧大厅实际加载了 Ares，不能据此编造“旧路径修了、新路径丢了修复”。

-LOG 也不能单独解释：004CA458 在调用日志函数之前求值，之前没有依赖日志开关的判空/分支。移除 -LOG 不会直接修复该处空指针。

尚缺同版本 EXE/规则、同场景下两种入口的模块与关键内存对比，以及旧路径失步现场。故目前不能断言 Syringe 导致、也不能断言与新路径无关。可检验的解释包括加载模块/内存补丁不同、会话或对象状态差异使旧缺陷更易暴露；都仍是待验证假设。

针对性的下一轮证据应固定同一游戏文件，分别从 YURI 内置大厅和当前启动器启动，记录 004CA430、工厂虚表、0064CC61 与 0064DEA0 的实际内存以及加载模块，并在 CRC 首次失配处截取工厂状态。该对照尚未执行，本次未启动对局或改写 EXE/DLL/INI。

## 身份与产物

- 当前 gamemd.exe SHA256：0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba。
- 当前 CnCNet-Spawner-NP2.dll SHA256：a0c23ecf5d0f83d826153de7ed29d955b40b5a25a28fa52dcfa0580cc4404c9a。
- 原始 zip 的精确栈行与 hook 表检查见 launch_path_result.json。
- 此次只新增分析脚本、结果与本文档，保留游戏及启动器文件不变。
