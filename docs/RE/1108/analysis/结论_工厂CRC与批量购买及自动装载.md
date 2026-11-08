# 2026-11-08 工厂 CRC、批量购买与自动装载调查

## 结论与证据边界

1. 三个包中的五份 except 全部是同一种 **写失步诊断报告时发生的二次访问异常**。直接缺陷已确认：FactoryClass::GetCRC 在输出 Object->RTTI 前没有判空，Factory.Object 为零时，004CA458 读取地址零。这个字段在正常生产完成、取消或对象失效时允许为零，不能据此推导工厂队列已损坏。
2. 未启用 AutoLoad 时，当前 ini_auto_loading 补丁没有发现破坏寄存器、栈、工厂状态或重复 CompletedProduction 的证据。已对实际 EXE 字节做 64 组受控 Unicorn x86 仿真；结论不等同于实机联机复现，也不证明所有间接函数绝无副作用。
3. 当前批量购买为 Shift 修饰符值 1 时发出专用事件 0x26，在同步事件执行阶段按 ClicksNum 重复入队。当前 expandmd99.mix!RULESMD.INI 的 [General] ClicksNum=7，第 499 行；EXE 默认 5。不是七次并发执行的鼠标线程。
4. 已确认一种可以解释高频输入时取消无反应的机制：OutList 容量 128 条，满时 UI 直接不入队取消命令，没有此分支内的重试。普通取消优先移除一个排队项，Shift 取消移除该类型全部排队项，再判断当前生产对象。买七个与普通退一个不是对称操作。持续买入、命令延迟和队列满都应与永久卡死区分。
5. **最初造成这些对局 CRC 失配的根因尚未唯一确定。** 现有包缺少逐帧生产/取消事件、工厂内存快照、各端 EXE/DLL 哈希与当局完整规则/地图。不能把首次失步定为自动装载或连点器。去掉自动装载也不会消除 GetCRC 的判空缺陷。

## 本次实际工具和身份

- 使用 D:/Application/REA-Infantry/ghidra_12.1.4_PUBLIC 的 Ghidra 12.1.4、该目录 JDK21，以新项目 factory_1108 导入当前 gamemd.exe，导出反编译、汇编、交叉引用。已有 gamemd_re 项目未改。
- REA MCP binary_session 确认其服务器没有配置 GHIDRA_INSTALL_DIR，Java 路径也未配置；因此实际深度分析使用上述已安装 Ghidra headless，未更改 REA 配置。没有冒称 REA MCP 完成了反编译。
- EXE SHA256：0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba。分析结束再次核对一致。
- expandmd99.mix!RULESMD.INI SHA256：a3728f78fb1166b3f8018f02c9ec3c9e9ee6c9e868d4eaacfad8e0c95c1cb28f。当前规则未发现 AutoLoad/AutoLoadInf；用户另确认未使用。不能用本地当前规则替代历史每端当局规则。
- Ghidra 对若干补丁跳转/间接调用边界识别不完整（包括 004FAA10 的警告、006AAD00 未建立函数），对应结论以实际字节反汇编及显式分支为准。不能将补丁入口的反编译参数推断当成原始 C++ 签名。

## 三份新记录

| 包 | 异常文件数 | EIP / ECX | SYNC 帧 | 直接调用来源 |
|---|---:|---|---:|---|
| except43.zip | 1 | 004CA458 / 0 | 5108 | 栈顶返回地址 0064FFCC |
| except44.zip | 2 | 004CA458 / 0 | 7029 | 同上 |
| except45.zip | 2 | 004CA458 / 0 | 42856 | 同上 |

所有 SYNC 的 Offending event Type=28（十进制，即 0x1C FrameInfo），不是购买或取消事件。0064C380 中的帧 CRC 不匹配分支调用 0064DEA0 输出同步报告；报告的 Factory CRCs 段在 0064FFC9 调用工厂虚函数 GetCRC，返回地址正是 0064FFCC。GetCRC 在 004CA452 取 [ESI+58h]，随后 004CA458 无保护读取 [ECX]。五份记录均 ECX=0、Access address=0，字节也与当前 EXE 对齐。

已查看全部十张截图：每组都有玩家显示同步错误界面、另一些显示 NPatch internal error；与部分端输出 SYNC 成功、部分端在输出途中崩溃一致。截图不能证明当时按住 Shift、使用连点器或刚取消生产。

### 同步差异的有效线索

- 43：两份 SYNC 中工厂条数 16 对 15、Unit 条数 42 对 41；一端 Caucasus 名下存在坐标 0,0、Mission=-1 的 MINIMCV，另一端没有。随机数状态也不同。这是生产/对象生命周期方向值得继续追的线索，但不是已确认由取消造成；0,0 与 Mission=-1 也不能单独证明损坏。
- 44：仅一份完整 SYNC，无法作跨端首个分歧定位。
- 45：两端工厂条数同为 33、所打印随机数相同，Factory CRCs 前 19 项相同，从索引 19 开始不同；两份正常报告指向玩家 ID=0 的同一 FrameInfo。缺少该源端完整报告，不能反推其最初分歧。
- CRC 报告每个类别只创建一次 CRC 累加器，遍历该类别对象时复用；因此后续多项 CRC 全不同可能是前面的差异累积，不能当成每个工厂或所有类型均被破坏。类型 CRC 差异也不等同于 ini 文件不同。
- SYNC 的 Event CRCs 段为空；没有记录逐次按键和生产命令序列，CommandCount 不是 OutList 当前占用量。

## 自动装载未启用路径

当前 is_applied 检查为 True，004FB64B JMP 00C4B000，精确 payload 匹配源码。执行顺序：

1. 00C4B000 MOV ECX,EBX；00C4B002 CALL 004CA1A0（原 CompletedProduction）。
2. PUSHFD / PUSHAD / SUB ESP,240h。
3. 检查运输对象、类型、Owner、规则 INI 指针与虚表；按类型 ID 查询 AutoLoad，缺省空串。
4. 返回零时直接跳 00C4B370：ADD ESP,240h / POPAD / POPFD / JMP 004FB650。
5. 不进入创建步兵、加乘员、OpenTopped 通知；这些路径没有被执行。

原 CompletedProduction 本来就在 004CA1BA 把 Factory.Object 清零，补丁没有额外引入这个清零。正常取消在 004CA0FF 也清零。真正 CRC 计算主体 004CA535 本身会判空，出错的是主体之前的日志取值。Ares/Ares/src/Misc/Bugfixes.cpp 的 issue 1520 / 4CA437 hook 正是跳过这段不安全日志到 004CA501；本次实际记录证明出错端没有绕开危险读取。

check_autoload_disabled.py 用实际 EXE 指令执行原调用与补丁调用，原 CompletedProduction 真实执行，只模拟类型 getter 与缺失键的 INI 返回；64 组均在 004FB650 汇合，通用寄存器、EFLAGS、ESP 与工厂字段一致。额外查询会增加指令耗时，但这些证据没有显示它会修改生产队列或引入这次空指针。

## 批量购买和取消交集

- UI 006AB741 -> 00B9EE30；修饰符值恰为 1 时使用事件 0x26，普通为 0x0E。另一购买入口 006AB4E8 -> 00B9EF70。
- 当前 EXE 的事件表已将 0x26 指向 00B9EE00，调用 004FA350 时批量参数为 1。原版头文件把 0x26 叫 PacketTiming，不能拿原版名称解释已修改 EXE。
- 004FA5C8 -> 00B9EEB0；第一次 DemandProduction 成功后按 Rules+19F9 的 ClicksNum 重复调用 004C9C70，后续调用返回值不检查，但每次仍经过原入队数量/限制检查。没有从这个循环跳进自动装载。
- 取消事件 0x10、Shift 取消 0x2E 均调用 004FAA10；后者设置 all 标志，循环调用 RemoveOneFromQueue(004CA620)，之后必要时 AbandonProduction(004C9FF0)。
- 当队列还有别的项目时，取消后会 StartProduction(004CA5A0)。正常取消不会直接执行生产完成 hook。
- 006AB204（全退）和 006AB236（单退）检查 [00A802C8] >= 80h 则直接跳 006AB28F，未把本次事件复制入 OutList。check_cancel_queue.py 对 0/127/128/129 四个占用值执行实际字节验证了边界。
- 此机制能丢失一次本地取消操作；锁步体系里尚未入队的本地命令丢失本身，不足以解释各端已执行游戏状态为何分歧。持续无法取消在停止输入并清空待发队列后是否仍存在，现有记录没有答案。

## 已完成与仍未知

已确认：本次全部 IE 的直接触发链、正常空对象合法性、批量购买配置与事件路径、满队列取消丢弃机制、自动装载禁用路径的寄存器/栈等价性。
仍未知：三局最初失步的第一条因果事件，以及玩家永久退不掉是否真的为 OutList 满、UI/工厂状态不一致或其他补丁引起。下一步能分辨它们的证据是：首次 CRC 分歧前的事件序列与各端工厂 Object/QueuedObjects/IsSuspended 快照，并绑定同一 EXE/DLL/规则哈希；不是仅收集最后的 004CA458。

本次仅新增分析文档、工具脚本和证据输出，未修改 gamemd.exe、DLL、INI 或启动器逻辑。
