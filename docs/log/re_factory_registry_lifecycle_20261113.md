# Factory 注册表与 4CA458 生命周期追踪（2026-11-13）

## 结论

Factory 构造时加入全局 Factory 指针数组，SYNC 报告按该数组枚举并调用每个 Factory 的 CRC 虚函数。Factory `+0x58` 是当前产品指针，可以在其生命周期中被清零；CRC 输出函数在清零时仍会解引用该指针，形成 `0x4CA458` 诊断阶段访问异常。

正常取消最后一个排队项目的已知路径，会先经 `0x4C9FF0` 清理当前产品，然后清空 House 的 Factory 槽并通过 Factory 虚表 `+0x20` 销毁实例。当前二进制的该虚表槽指向 `0x4CA770`，它会从 SYNC 使用的 Factory 注册表中移除实例。因此，“最后一个项目取消完成后，已销毁的 Factory 仍留在 SYNC 列表里”不符合这条静态控制流，不应作为当前根因假设。

仍未解释样本中的空 Factory：需要继续查找 `0x4C9FF0` 的其它调用者、空队列状态与 Factory 删除的边界，以及队列非空时重启生产但未能重新绑定 `Factory+0x58` 的路径。取消处理若留下待生产队列，会调用 `0x4CA5A0` 并提前返回，不走空队列销毁分支；该调用的失败/延迟绑定情形是新的可检验点。静态分析尚未证明它会造成任何一次事故。

## 当前 EXE 的指令证据

目标文件 SHA-256：`0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`，ImageBase `0x00400000`。Ghidra 12.1.4 对该文件运行只读 headless 分析；脚本执行后丢弃项目变更。

- `0x4C98B0` Factory 构造函数把 `Factory+0x58` 初始化为零。随后 `0x4C9974–0x4C9989` 递增 `A83E40` 并把 `this` 写入 `A83E34[index]`。同一构造函数还登记到另一对象集合 `B0F720`。
- `0x64DEA0` SYNC 报告循环读取 `A83E40`，从 `A83E34[index]` 取 Factory 并调用 vtable `+0x34`。该槽指向 `0x4CA430`。`0x4CA452` 读取 `Factory+0x58`，`0x4CA458` 无判空地读取 `[ECX]`。
- 当前 PE 的 Factory vtable 起点为 `0x7E88D0`；槽 `0x7E88F0`（`+0x20`）原始指针值为 `0x004CA770`。`0x4CA770` 查找 `this` 在 `A83E30` 管理的数组中的索引；找到后递减 `A83E40` 并左移后续指针，随后也从第二个集合 `B0F720` 移除。此处通过 raw PE 指针和 Ghidra 指令核验，Ghidra 未自动将 `0x4CA770` 建为函数入口。
- 取消处理 `0x4FAA10` 调用 `0x4C9FF0` 后检查 `Factory+0x50`（排队数量）。数量非零时调用 `0x4CA5A0` 并返回；数量为零时按类别清空 House 对应 Factory 槽，再调用 Factory vtable `+0x20`，即 `0x4CA770`。
- `0x4CA5A0` 仅在队列非空、`Factory+0x58==0` 且额外状态允许时继续；它先弹出一个队列项，再调用队列类型的 vtable `+0x40`。对照 `Ares/small_Ares/yrpp4ida.h` 中的 `TechnoTypeClass_vtbl` 继承布局，该槽对应 `AbstractClass::GetArrayIndex`，不是生产类别。索引非负时才继续取类型并调用 `0x4FA350`；若索引为负，函数直接返回，已弹出的项目不会恢复，Factory `+0x58` 仍为空。调用者 `0x4FAA10` 在调用前已因队列非空进入该分支，调用后无条件返回，不重新检查队列；因此即使被弹出的是最后一项，Factory 也不会在这次路径中销毁，仍可留在 `A83E34`。这构成一个具体的坏队列/类型索引候选；正常注册的产品类型理应具有非负数组索引，尚无证据表明事故中发生了无效索引。
- `0x4CA1A0` 在特定状态 `0x36` 下也会清零 `Factory+0x58` 并复位状态字段；其调用者至少包括 `0x4FB0E0` 路径、`0x4501AF` 和 AutoLoad 扩展 `0xC4B002`。必须按调用者分别核对后续是否移除 Factory，不能把单独清零等同于注册表残留。
- AutoLoad Hook 位于 `0x4FB64B`，payload 的“未配置 AutoLoad”早退目标为 `0x4FB650`。该地址之后的原始代码继续读取调用参数，并在 `0x4FB663` 调用 `0x4FAA10`；原始 `CompletedProduction` CALL 返回后也会沿同一段代码继续。因此当前证据不支持“AutoLoad 未配置时早退跳过了 Factory 后处理”。`0x4FAA10` 最终选中哪一类 Factory 槽仍取决于调用参数，尚未把该具体生产完成场景的参数值逐项映射到其销毁分支。

## NP2 线索的关系

该结果没有证明 Spawner/Protocol Zero 导致空指针或首次同步分歧。它排除了一个较窄的解释：已完成的最后一项取消，不会按当前路径留下仍在 `A83E34` 中的 Factory。Spawner 仍可能通过事件调度使其它 Factory 转换路径更容易暴露，但必须在首个 FrameInfo CRC 分歧前采到 Factory 注册表数量、实例身份、`+0x50/+0x58/+0x24/+0x70` 变化，才能建立因果关系。

## 2026-11-13 追加：队列重启分支与生产退出调用链

使用 `D:\Application\REA-Infantry\ghidra_12.1.4_PUBLIC` 的 Ghidra 12.1.4 headless，对现有 `gamemd_re` 项目以 `-readOnly -noanalysis` 运行新探针；程序 SHA-256 仍为 `0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`。本次没有修改或执行游戏，也没有保存 Ghidra 项目变更。指令与伪代码保存在 `log/ghidra_factory_queue_probe_20261113.txt`，脚本为 `tools/ghidra/FactoryQueueBranchProbe.java`。

- `0x4CA5A0` 的实际指令确认：入口要求队列计数 `+0x50 != 0`、当前产品 `+0x58 == 0`，以及状态 `+0x38 == 0` 或标志 `+0x70 != 0`。它取队列头项目后立即递减计数并左移剩余队列，再调用项目 vtable `+0x40`。YRpp vtable 布局将此槽映射为 `GetArrayIndex`；返回值小于零时跳到函数尾，不会恢复队列头，不会给 `+0x58` 赋值，也不会自行销毁 Factory。
- `0x4FAA10` 仅在所选 Factory 的 `+0x50` 计数非零时调用 `0x4CA5A0` 并立即返回。只有调用入口时队列已空，才进入类别分支清空 House 上对应 Factory 槽并调用 vtable `+0x20` 的注册表移除/销毁路径。因此如果 `0x4CA5A0` 因 `GetArrayIndex < 0` 早退，无论该项目是否为原队列最后一项，静态控制流都允许 `+0x58 == 0` 的 Factory 继续留在 SYNC 枚举数组中。
- `0x4FB0E0` 的一个生产退出分支在调用 `0x4FAA10` 前调用 `0x4CA1A0`。当 Factory 状态 `+0x24 == 0x36` 且 `+0x58 != 0` 时，`0x4CA1A0` 会清空 `+0x58`、复位状态并设置 `+0x70`，随后调用者继续进入 Factory 后处理。这里解释了对象字段如何在正常路径清零；是否因此成为报告遍历时的异常状态，取决于重新启动生产的结果和队列内容。
- 因此负返回值不表示合法产品“没有生产类别”，而表示其 `GetArrayIndex` 为负，指向队列内容/对象身份异常或索引尚未初始化。下一项具体核验应确认各可入队类型何时获得数组索引、是否有合法的临时负索引生命周期，并查清 `0x4FB0E0` 到 `0x4FAA10` 的参数取值。

该结果使 Factory 状态路径更具体，但仍未把它与 NP2 建立因果联系。NP2 的 Protocol Zero 改变事件队列/执行时序，有可能改变生产退出和后续事件的相对次序；必须在受控双端运行中于首次 FrameInfo CRC 分歧之前捕获 `A83E34/A83E40` 与 Factory 字段变化，才能验证这一推断。

## 证据文件

### 生产请求被拒绝：无需负类型索引的候选

新增 `tools/probe_factory_restart_denied.py` 在 Unicorn 中执行当前哈希 EXE 的真实 `0x4CA5A0` 队列弹出和 `0x4FA350` 请求拒绝返回链。使用真实步兵类型虚表、人工正索引 7，分别放入 1 项与 2 项队列；人工强制 `0x4FA438` 的 `FindFactory` 返回空，House 准备、类型查询和日志函数使用桩。两例均断言通过：队列减少 1，`Factory+0x58` 仍为零，`EAX=3` 返回到重启函数的调用者。结果见 `log/re_factory_restart_denied_20261113.json`。

当前 PE 指令说明 `0x4CA5FD..0x4CA60C` 传入生产请求的最后一个参数为 0；首个 FindFactory 失败后 `0x4FA44D` 因该参数直接进入 `0x4FA48A`，不执行放宽条件的第二次查询，记录日志后返回 3。`0x4CA611..0x4CA613` 紧接调用直接退出，不检查返回值、不恢复队列、不在此处删除 Factory。已知上层 `0x4FAA10` 在重启后同样直接返回。因此这是比负索引更普通的空产品保留候选，后续调查应优先核查工厂查找条件和生产请求失败，而不是只追踪异常类型索引。

严格限制：本实验人工指定拒绝条件，未执行实际 FindFactory、后续 House 更新、Factory 注册表、SYNC 或联机；未证明正常输入可达或玩家事故由此产生。它也没有证明队列丢失会直接造成首次 CRC 分歧；所有客户端一致拒绝时可能完全同步。只有比较双方在同一生产事件上 FindFactory 的结果、拒绝原因和后续 Factory 状态，才能连接到 NP2/首次失步。

### 队列类型索引的原始 PE 核验

追加查找证据：四种产品类型虚表 `+0x94` 均为 `0x5F7900`。只读 Ghidra 将原本未识别的该入口建为临时函数并导出完整指令/伪代码，见 `log/ghidra_factory_findfactory_probe_20261113.txt`；项目修改按只读模式丢弃。该函数枚举 `House+0x6C` 建筑数组，计数为 `House+0x78`；排除 `Building+0x81` 非零、生产类别不匹配、需要供电但 `+0x660` 为零、当前/待执行任务为 19（Selling）、CanBuild 不满足、Owner 掩码无交集等候选。字段命名依据 YRpp，指令条件则来自当前分析数据库；没有逐个验证这些建筑状态在事故中的取值。

`tools/probe_factory_restart_denied.py` 已推进到执行真实 `FindFactory`：仅替代其 GetOwners 虚调用，House 建筑计数人工设为 0，其余查找入口和空列表返回路径执行原机器码。1/2 项队列两例仍通过（队列减一、Object=0、返回3），结果另存 `log/re_factory_restart_empty_buildings_20261113.json`，保留旧的强制拒绝实验结果。空建筑列表是人工初始状态，未验证“仍有排队 Factory 且最后一座工厂已消失”的完整实机生命周期；不能将它提升为玩家可达复现。后续应检查最后工厂出售/摧毁的清队列顺序，以及有建筑但断电/出售/CanBuild拒绝的真实状态。

`tools/probe_factory_type_index.py` 直接读取当前 PE，结果为 `log/re_factory_type_index_20261113.json`。四类候选虚表的 `+0x2C` 分别返回 InfantryType=16、BuildingType=7、UnitType=40、AircraftType=3，与类型身份吻合；其 `+0x40` 分别指向 `0x524D60/0x465DB0/0x748180/0x41CFD0`，四处机器码均为 `8B 81 F8 0D 00 00 C3`，即 `mov eax,[ecx+0xDF8]; ret`。这为 GetArrayIndex 槽位推断提供了直接二进制支持，但没有观测事故队列项。

历史反汇编还显示步兵构造 `0x5236B3` 和飞机构造 `0x41C8C6` 先将 `+0xDF8` 初始化为 -1。飞机随后将自身登记到类型数组，再在 `0x41C974..0x41C991` 查找自身并把结果写回 `+0xDF8`；查找失败时仍为 -1。因此负索引确实是构造期允许的中间值，也可能在登记失败后留下，不能仅凭负值断定内存被写坏。尚未证明这种对象能进入正常生产队列，历史转储的构造窗口也尚需与当前 PE 逐字节绑定。该假设应保留为低证据候选，并继续审计 `0x4FA350` 的创建失败/拒绝生产分支，不能因候选具体就把它等同于最初失步原因。

- `log/ghidra_factory_registry_probe_20261113.txt`：Ghidra 12.1.4 指令、调用者及 `A83E30/A83E34/A83E40` 交叉引用。
- `tools/ghidra/FactoryRegistryProbe.java`：只读 headless 探针；按只读工程执行，未保存分析项目改动。
- `docs/RE/1108/analysis/factory_ghidra.txt`：现有 `0x4FAA10`、`0x4CA5A0`、`0x4CA430` 和 `0x64DEA0` 反汇编/伪代码。
- `Ares/small_Ares/gamemd.disasm.txt`：构造、`0x4CA770` 集合移除、Factory 虚表指针与原始指令转储。

范围限制：这是当前仓库 EXE 的静态控制流与指令证据，没有在双端对局中观测数组状态；也没有确定事故玩家 EXE/DLL 哈希。结论不能扩展到不同构建或未审计的运行时补丁。

### 2026-11-13 补充：工厂可用性变化后的队列清理反证

只读导出新增四个调用者 `4500F0/50A5C0/4FDD10/509140`，完整证据见 `log/ghidra_factory_building_cleanup_20261113.txt`。Ghidra 正常结束并明确丢弃只读项目改动。YRpp `HouseClass.h` 将 `509140` 命名为 `Update_FactoriesQueues(AbstractType,bool,BuildCat)`，注释要求在工厂可用性变化后调用；名称为辅助解释，以下控制流由导出的指令确认。

`509140` 选择 House 对应生产槽（53AC/53B0/53B4/53B8/53BC/53CC）。从队尾倒序对排队类型执行虚表 +94 查询，参数为 `(1,0,1,House)`，无候选时删除并压缩队列。若当前产品非空，也查询其类型；失败则 `50921C -> 4C9FF0` 清理产品，再 `509223 -> 4CA5A0` 尝试下一项。函数末尾 `50928C..5092A0` 重新检查 Object 和队列计数，两者均零时调用 Factory vtable +20 析构。与 `4FAA10` 在队列重启后直接返回不同，这个调用者确实有重启后的空状态收尾。

影响：之前人工“House.Buildings.Count=0 且仍有队列”的 Unicorn 实验只证明局部函数行为，不能再用它支持“正常失去最后工厂必然残留空 Factory”。若先经过此完整清理，队列可能已被清空，Factory 随后析构。仍有工厂但 stricter 查询失败（查询参数不同）、清理调用前的窗口、其他调用路径是否留下空产品，需要分别验证，不能推断为已发生。

其它边界：`50A5C0` 与 `4FDD10` 均存在按 Factory+6C 匹配 House、清理并调用 +20 析构的全局注册表倒序遍历。尚未准确命名这两大函数的所有触发条件，不能直接称其为建筑摧毁路径。`4500F0` 则操作 Building+524 的 Factory，多个分支清理/完成后析构并将该字段清零；不要与 House 生产槽混为一谈。当前数据库包含 C335A0 等自定义代码调用，本文仅断言当前哈希构建，不外推原始发行版。

下一步明确入口：`509140` callers `452260/452360/445880/44F820`，以及未归属函数的 `4415D8/449267/449284`。应核对建筑可用性变化标志和调用顺序，并将 509140 入口/出口及析构作为 EXE-only 生命周期记录点。本轮未执行双端游戏，未证实 NP2 导致首次失步。

### 建筑侧调用者与局部 CPU 清理验证

`log/ghidra_factory_availability_callers_20261113.txt` 新增 `452260/452360/445880/44F820` 的真实指令和伪代码。YRpp 将前两者命名 GoOnline/GoOffline；当前指令分别先写 Building+660 为1/0，随后在 BuildingType+EB8 非零时调用 `509140`。因此不是所有失电都意味着生产对象被销毁；还要核对查询是否要求供电，以及走暂停还是取消路径。另两个大函数的调用点分别为 `445E14`、`44FCFC`，尚未准确绑定其全部建筑生命周期语义，不称已完成出售/摧毁顺序证明。

新建 `tools/probe_factory_availability_cleanup.py`，通过 `conda run -n waw2 python tools/probe_factory_availability_cleanup.py` 验证通过，结果为 `log/re_factory_availability_cleanup_20261113.json`。对当前固定 SHA256 的真实 `509140` 机器码，人工构造步兵 House 生产槽、Object=0、队列0/1/2/10项，虚表 FindFactory 桩均返回0。四例均真实执行倒序删除/压缩队列和末尾空状态判断，最后恰好调用一次析构桩；检查了每次查找参数 `(1,0,1,House)`，未执行实际析构。由此确认该清理入口能消除人工空建筑候选中的空 Factory，限制先前局部重启实验的外推范围。

严格限制：该实验不运行 FindFactory、建筑生命周期、真实析构、House 槽清理或联机事件，不能证明清理总是及时执行。只能证明一旦上述人工状态进入完整509140入口，其末尾不会遗漏“队列已空且产品为空”的析构调用。

### EXE-only 环形记录机器码基础实现

新增 `tools/prototype_factory_ring.py`，其 `payload()` 产生不依赖 DLL/导入函数的32位机器码；仅向调用者分配的固定内存写入，不读取 Factory 指针、不分配内存、不写盘。cdecl 输入七个DWORD：frame/kind/factory/object/queue_count/caller/aux，32字节记录另含本地提交序号。头部记录下一槽位、本地32位序号、饱和保留条数。序号回绕时读取必须依赖槽位顺序，不能按无符号数大小排序。

执行 `conda run -n waw2 python tools/prototype_factory_ring.py` 通过。Unicorn 六组测试容量2/8/256、初始序号0/FFFFFFFC，每组写入3倍容量+1条随机输入。逐次验证七个通用寄存器、ESP、EFLAGS（含DF=1）和调用参数不变；最终验证全部保留记录的内容与顺序，包括多轮覆盖和序号回绕。保存结果 `log/re_factory_ring_primitive_20261113.json`。

这是可执行的机器码原语而非玩家可用记录补丁。仅支持初始化正确、单模拟线程、不可重入使用；payload/header/records/stack须独立映射，外层集成还需验证范围与权限。记录提交和头部更新不是异常原子事务；尚未实现中途崩溃恢复、磁盘转储、生命周期ID、hook参数捕获、事件回放及NP2兼容检查。没有安装到游戏，不能称已能在下次玩家事故时采集。此原语不涉及原始CRC计算或游戏状态修复。

### Factory 入口记录跳板：原指令与挂钩对照

新增 `tools/probe_factory_ring_hooks.py`，复用内部环形 writer，生成四个入口的记录跳板：4CA5A0 restart（覆盖7字节）、4C9FF0 abandon（6字节）、4CA1A0 complete（5字节）、4CA770 destructor（6字节）。覆盖字节逐一与当前SHA256 PE核对，均无相对分支。跳板先 pushfd/pushad，记录原始调用返回地址、Factory、+58产品、+50队列数和当前模拟帧，再恢复寄存器/标志、重放覆盖指令并跳回续接点。析构记录发生在析构函数修改对象之前。当前尚未增加构造登记/生命周期ID，因此指针仍只能作为端内暂时关联。

`conda run -n waw2 python tools/probe_factory_ring_hooks.py` 通过12组对照：四入口各覆盖空产品空队列、有产品7项队列、空产品512项队列，包含DF置位标志。真实执行原PE入口与挂钩入口至覆盖指令末尾，验证通用寄存器、ESP、EFLAGS、明确压栈保存值、调用者栈内容和全部8个记录DWORD一致。结果 `log/re_factory_ring_hooks_20261113.json`。

验证边界修正：第一轮把 `sub esp,0xC` 新分配但未初始化的局部空间也逐字节比较，导致 abandon 用例失败。跳板临时压栈会改变ESP以下旧内容，这些字节不属于ABI承诺；修正验证为只比较活跃调用者栈和原指令明确保存值。不能据此排除游戏代码依赖未初始化局部栈的潜在行为，完整函数/实机测试仍必要。未伪称栈下全部内存不变。

仍未生成PE、未安装补丁、未验证Syringe注入后的覆盖冲突，也未实现首次CRC分歧转储；此产物是记录集成原型，不能作为玩家可用版。writer要求单线程不可重入、有效Factory输入和独立可写缓冲区，外层集成必须逐项证明这些条件。

### 独立 PE 候选与实际映射跳板验证

新增 `tools/build_factory_ring_candidate.py`，仅接受固定哈希输入并拒绝覆盖现有输出或生产EXE；校验PE32固定基址、无重定位/证书、节表剩余空间及四个覆盖点原字节。新增 `.wawrec` 节，写入writer与四个跳板，虚拟零初始化空间分配4096条32字节记录及头部。仍为实验性可写可执行节，无持久化；未来发布前需拆分权限并实机验证。输出 `log/re_candidates/factory_ring_20261113/gamemd.exe`（5,574,656 bytes），SHA256 `5fd4da48e96c6bd923d7b1dd8c7828a8253839146a00be38e345567b3aa60e31`。同目录 `.exe.json` 保留布局、覆盖前后字节和限制。

`probe_factory_ring_hooks.py` 增加 `--candidate`：核验候选与清单哈希，从候选PE真实映射加载并执行已经写入的跳转/跳板/writer，不在执行前另行覆盖其机器码。以原EXE入口为对照的12例通过；证据 `log/re_factory_ring_candidate_hooks_20261113.json`。验证使用SizeOfImage分配映射并零初始化VirtualSize超出文件原始数据的区域；第一轮只按pefile映像字节长度映射，读BSS区域失败，修正模拟加载方式后通过。未以模拟器映射声称Windows加载验证完成。原合成布局12例回归也通过。

生产 `gamemd.exe` SHA256 复核仍为 `0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`，未修改。候选未启动、未替换游戏、没有Syringe注入后内存覆盖检查或双端验证；没有失步入口转储、事件历史、构造ID或完整生命周期回放，不能交给玩家。原型实际只记录四种入口的前置状态，不能误称已经能解释4CA458来龙去脉。

### 首次诊断前文件转储原语

从当前PE导入表确认已有 CreateFileA=7E11BC、WriteFile=7E11A0、FlushFileBuffers=7E12C4、CloseHandle=7E11E0、GetLastError=7E1200、SetLastError=7E12B4。因此记录器无需新增注入DLL，也不必新增这些导入。使用Windows自带API不等于依赖额外扩展DLL；该方案仍将自己的全部代码写入EXE。SYNC入口64DEA0开头原字节为 `55 8B EC 83 E4 F8`，若后续挂钩可完整重放这6字节，但本轮尚未修改该入口。

新增 `tools/prototype_factory_ring_dump.py`：生成32位转储机器码，保存通用寄存器/EFLAGS和线程LastError，清DF以满足API调用约定；CREATE_NEW创建文件，循环处理部分WriteFile写入，对写入失败/零进展/过量报告终止，成功完整写入后FlushFileBuffers，已成功创建的句柄在写入失败或刷新失败时仍关闭，最后恢复调用者LastError和现场。固定首文件名避免覆盖旧事故，但旧文件存在会使下一次创建失败，尚不能直接部署。

`conda run -n waw2 python tools/prototype_factory_ring_dump.py` 六组Unicorn测试通过：success/partial/create_failure/write_failure/zero_write/flush_failure，使用会破坏caller-saved寄存器、标志和LastError的显式stdcall API桩；逐例验证现场恢复、句柄关闭以及完整/部分数据行为，partial场景每次最多写73字节直至768字节全部保存。证据 `log/re_factory_ring_dump_20261113.json`。

限制：未实际访问文件系统、未接入PE候选或SYNC、未生成带版本/长度/校验的文件头、未上报失败原因；刷新失败不保证落盘，失败可能留下不完整文件，现有文件不会自动改名。仍须实现唯一文件命名和可靠解析/截断识别。该原语只能为后续取证打基础，不是已实现的玩家事故采集功能。

### SYNC 入口转储已接入独立候选（仅模拟文件接口验证）

`build_factory_ring_candidate.py --sync-dump` 新增64DEA0入口跳板：先调用内部转储原语，再重放 `55 8B EC 83 E4 F8`，续接64DEA6。构建时逐项校验八个已有IAT地址；无新导入。保存名为 `WAW_FACTORY_<PID八位十六进制>_<GetTickCount八位十六进制>.bin`，不使用CRT格式化，CREATE_NEW避免覆盖；同进程同tick碰撞仍会失败，未实现重试。

文件以64字节头部开头，格式 `<8s6I32s`：magic `WAWFRNG\0`、版本1、容量4096、记录宽度32、运行头偏移64、记录区偏移4160、文件总长135232、来源EXE SHA256原始32字节。运行头为next/sequence/retained，后接页间填充和4096槽记录。scratch写入计数位于转储范围外。这里没有内容校验和或事故阶段元数据，解析仍须检查长度、边界与保留记录序号。来源哈希是磁盘源文件身份，不能证明注入后的代码身份。

独立候选 `log/re_candidates/factory_ring_sync_20261113/gamemd.exe` SHA256 `76dd939e2cf98e52543612004ded469e7ce54427f90963f311a638c4e6728746`。原候选保留未覆盖。新增 `tools/probe_factory_sync_candidate.py` 从该PE加载实际机器码，对照原PE入口执行至64DEA6：success/partial/create_failure/write_failure四例通过，成功/部分写入得到完整135232字节，检查文件头、来源哈希、环形头和人工一条记录；分段每次最多4093字节。验证了PID/tick十六进制文件名、句柄关闭、LastError恢复、所有通用寄存器/ESP/EFLAGS与原始对照一致，包含非8字节对齐栈与DF置位。证据 `log/re_factory_sync_candidate_20261113.json`。通用dump原语六例和新候选Factory入口12例回归通过。

明确边界：文件API为显式测试桩，未真实落盘、未经Windows加载器或真实游戏执行；此处是进入SYNC报告时的快照，不能称首次CRC分歧钩子。未增加事件数据、构造世代ID、FindFactory返回及House清理出口记录、NP2注入后覆盖校验、失败状态、文件解码器和双端验证；尚不交付玩家。原64DEA0之后报告仍可能在4CA458崩溃，当前候选未合并空指针保护，但转储代码位置先于该报告遍历。只有实际运行和文件验证才能确认这一设计在玩家场景有效。

### Windows 原生32位落盘验证与解码器

新增 `tools/validate_factory_dump_windows.py`：通过系统自带 SysWOW64 PowerShell 独立x86进程运行转储机器码，C#测试壳只负责VirtualAlloc/复制测试数据/解析kernel32真实导出/调用机器码。为避免占用游戏固定IAT地址，payload增加可选测试IAT参数，默认生产IAT完全不变；测试壳没有替代CreateFileA/WriteFile/FlushFileBuffers/CloseHandle实现，实际执行Windows API。process-only ExecutionPolicy Bypass未更改系统策略。输出隔离在自动新建的 `log/factory_dump_native_*` 子目录。

执行 `conda run -n waw2 python tools/validate_factory_dump_windows.py` 成功：x86 PID31716，真实文件 `log/factory_dump_native_hl1elwuz/WAW_FACTORY_00007BE4_00CD40FB.bin`，768字节逐字节一致，SHA256 `f3a25aa93aa2fbba28d79260535bbd6a5eb0fc1c24a8b0f04e12b484c1dfe363`。证据 `log/re_factory_dump_windows_20261113.json`，子目录保留测试壳、机器码、输入、stdout/stderr、结果。该文件是原语测试数据，不是游戏事故，也不是完整版本1环形文件。此次未在原生执行中单独验证寄存器或LastError保留，相关断言仍来自Unicorn。

新增 `tools/decode_factory_ring.py` 支持版本1格式，按next/retained重建端内顺序，处理序号32位回绕；拒绝截断/追加、非法容量/布局、运行头不一致和保留槽序号不连续。不会把指针当作跨端ID，也明确标注满环可能覆盖历史、没有内容认证或全部破坏检测。`tools/test_decode_factory_ring.py` 的三组测试（多子用例）通过，包含空/部分/满/多轮覆盖/序号回绕以及坏头/坏序号/截断拒绝。SYNC候选验证已接入该实际解码器，完整及部分写入两种导出都成功解析为人工abandon-entry记录，四类候选SYNC路径回归通过。

验证层次现在是：原语真实Windows落盘已证实；候选PE的SYNC转储及解析在模拟API下已证实；完整游戏进程、注入后代码身份、真实事故和双端仍未验证。不要混淆这三个层次。

### NP2 静态冲突核验与真实拒绝链前后记录

新增 `tools/audit_factory_ring_np2.py` 直接读取当前固定哈希NP2的164个syhks00条目，与候选manifest每个覆盖区间相交比较。最新六处（4CA5A0/4C9FF0/4CA1A0/4CA770/4CA611/64DEA0）均零声明覆盖冲突，证据 `log/re_factory_ring_np2_overlap_20261113.json`。边界严格限于声明表，不涵盖启动动态写入、注入后内存、重入或线程模型；不构成NP2兼容证明或因果免责。

新增可选 `--restart-exit` 钩子4CA611，覆盖 `5F 5E C3 90 90`（POP EDI/POP ESI/RET及两字节原NOP）；记录发生在恢复ESI/EDI前，以ESI为Factory，从原栈+8取得调用返回地址。类型5记录auxiliary=原始EAX，解码标记restart-exit-raw-eax。未调用生产请求的提前出口EAX无请求状态语义，不能直接当成功/失败。代码使用入口未用的独立100偏移槽，不改返回地址或生产请求参数。未证明NOP区域无任何动态入口，实机覆盖检查仍必要。

新候选 `log/re_candidates/factory_ring_exit_20261113/gamemd.exe` SHA256 `b220342bef455046629a8e6d5cbcce66190e7a4d1ac3eaa1f29cd6f015ba0fed`，原候选保留。候选四入口12例+退出3例（EAX=0/3/FFFFFFFF）对照通过；退出验证真实执行POP/POP/RET到人工调用者，核对寄存器、ESP、标志及记录。SYNC导出四例也回归通过，最新证据均携带该候选哈希。

进一步给 `probe_factory_restart_denied.py` 增加候选输入：从候选PE执行完整4CA5A0→4FA350→真实FindFactory空建筑表→拒绝返回3→退出钩子→调用者。人工队列1/2项两例通过，记录准确显示入口(kind1) Object0/queue=N，退出(kind5) Object0/queue=N-1/auxiliary3，前后调用来源相同。证据 `log/re_factory_restart_recorded_20261113.json`。这比只测试独立跳板更进一步，证实原型能捕获既有拒绝链的前后状态，但人工建筑列表和其它桩限制不变，不提升为玩家可达复现。尚无事件或双方首次CRC因果证据。

### 真实游戏＋NP2 隔离运行与原生记录验证

新增 `tools/validate_factory_candidate_startup.py`。仅接受现有PlayerCount=1、无OtherN/Tunnel段的spawn配置；创建新的 `log/factory_game_startup_*`，复制DLL/配置/Syringe/候选及shader，以硬链接共享只读输入MIX资产（不改MIX内容），只修改副本ddraw设置。以Syringe启动一个单人+AI场景，仅ReadProcessMemory观察，结束时只终止可验证路径位于本次隔离目录的自建进程。未创建在线玩家连接、未注入Frida、未强制SYNC或构造测试事件。

第一次测试未找到游戏进程：Syringe parser要求目标名显式双引号，Python参数列表会对无空格gamemd.exe省略引号。对照项目diagnostic.c已有命令和Syringe内usage字符串，改为明确的 `"<isolated Syringe.exe>" "gamemd.exe" -SPAWN -LOG` 后成功。早期Path.hardlink_to不受当前waw2 Python支持，改为os.link。失败目录保留，不假称其启动成功。尝试computer-use时旧sky和当前CUA均报告native pipe不存在，未使用其他UI自动化替代；实机判断完全来自进程、日志和内存。手动重试的自建Syringe PID25640已经核验路径并停止。

第一次成功运行目录 `log/factory_game_startup_ou_ja49x`，PID11332，30次0.5秒采样，采样帧到2903，环形头累计60条；NP2从未加载到已加载，六处挂钩全程字节符合manifest，无读失败。Syringe日志确认创建hooks；退出码F来自测试结束时主动终止，不是自发崩溃。

第二次成功运行目录 `log/factory_game_startup_2goa0gpj`，PID9400，候选SHA256 b220342bef455046629a8e6d5cbcce66190e7a4d1ac3eaa1f29cd6f015ba0fed；加载模块NP2磁盘哈希a0c23ecf5d0f83d826153de7ed29d955b40b5a25a28fa52dcfa0580cc4404c9a。30次采样到4000帧，六处记录挂钩均无覆盖，读错误0。采样结束后做头部前后相等校验的只读内存快照并成功用实际解码器解析：144条，abandon-entry64、complete-entry40、destructor-entry40，记录帧55..4345（快照晚于最后一次周期采样，所以高于4000正常）。没有restart-entry/exit事件，不能宣称该实机测试覆盖了人类House生产取消/队列重启。记录及快照保留在该目录 `read_only_memory_snapshot.bin/.json`；总结果 `log/re_factory_candidate_startup_20261113.json`。

实机前四条：帧55 Factory0xECB9CE0 abandon-entry/Object0/queue0/caller4C9C8E；帧542 complete-entry/Object0x1869C138/caller4501B4；同帧destructor-entry/Object0/caller4501C9；同帧abandon-entry/Object0/caller4CA7EF（析构内部）。实际64条abandon和40条析构入口Object均为0，支持“正常生命周期允许空产品，不能见空即断言内存损坏”的解释。此处来源是当前隔离单人游戏，不是历史玩家事故，也没有进入SYNC。

这使证据从纯模拟提升为当前候选在真实游戏/真实NP2下启动、执行并记录的局部兼容性；不能推广为所有动态路径安全、双端确定性或RE根因。文件本身由主机读取内存保存，不是游戏SYNC触发落盘。尚未验证真实游戏中的SYNC导出和后续4CA458保护，也没有构造ID、网络事件、首次CRC帧或因果回放。全部自建游戏/注入器进程已结束；生产EXE复核仍为0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba。

### 游戏进程内真实落盘自测通过（非自然失步）

`build_factory_ring_candidate.py --selftest-dump` 仅供隔离自测：在第一条complete-entry记录后调用同一个内部dump函数一次，flag置于转储区外，继续重放原生产入口。它不强制SYNC、不改模拟产品状态，但同步写盘本身会暂停线程；不可用于正式玩家版本。自测文件magic改为WAWFTST\0，解码必须显式allow_selftest；正式WAWFRNG格式仍独立。新增默认拒绝自测文件测试，解码器四组测试通过。

明确作废早期未独立标记的试建候选 `log/re_candidates/factory_ring_selftest_20261113/gamemd.exe`（d85d9a...27bf9），它未启动、不能发布，避免把它的潜在输出当真实事故。实际运行的是带独立自测magic的 `log/re_candidates/factory_ring_selftest_marked_20261113/gamemd.exe`，SHA256 f60cbe1f4f32b2bf0acf5dca93761f5cf354e05fcd0fecd5c2b06f9d351bf281。

隔离目录 `log/factory_game_startup_tor7a560`，真实游戏PID17976，真实NP2哈希a0c23ecf5d0f83d826153de7ed29d955b40b5a25a28fa52dcfa0580cc4404c9a。游戏在第一次正常生产完成时自行调用真实Windows文件API，生成 `WAW_FACTORY_00004638_00DAB88D.bin`，135232字节，PID命名4638十六进制=17976；实际解码得到selftest=true、保留2条、源哈希正确。解码结果 `game_dump_decoded.json`。主机没有代替游戏写这个文件；同目录另一个read_only_memory_snapshot才是主机内存采样，二者不可混称。落盘后游戏继续到周期采样3627帧，快照保留110条：abandon48/complete31/destructor31。

运行结果由 `startup_result.json` 和最新 `log/re_factory_candidate_startup_20261113.json` 保存。旧运行代码limitations中沿用了“只有自然SYNC才预期dump”的文字，此项不适用于本自测，已修正脚本后续输出；本段明确覆盖该不准确表述，原运行证据不改写。实际命令显式--selftest-dump且文件magic已证明自测来源，不是自然RE。

目前可确认候选内部dump在真实游戏模拟线程和真实NP2加载下能够写出可解析文件，并继续生产。尚未真实执行64DEA0 SYNC转储跳板，未触发历史4CA458、未双端验证，不能称已实现RE复盘或找出根因。生产EXE哈希仍0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba；自建测试进程按路径停止。

### 构造返回记录与端内生命周期关联已实机验证

核对当前PE构造结尾4C99FB原字节 `8B C6 5E 5B 83 C4 0C`，后续4C9A02为RET。构造体中+50/+58均先初始化，再尝试登记A83E34和B0F724；存在登记失败仍返回的分支，所以构造返回事件不能当作登记成功证据。新增kind6 constructor-exit，在结尾ESI仍是Factory时记录；原调用返回地址位于原ESP+20，pushfd/pushad后读取ESP+56。完整重放7字节并续接RET，不读未初始化的构造入口字段。`tools/probe_factory_constructor_record.py` 对照真实PE尾指令与跳板执行至调用者，验证返回EAX、恢复寄存器/栈/flags及记录字段，通过。

构建新增可选--constructor-exit，独立跳板位于节E00槽；记录器仍不向Factory自身加字段。解码按实际保留的构造事件分配capture-local ID `slot:sequence`，同地址下一次构造才开始新ID；析构入口后的内部Abandon仍归原ID，并标明destructor_entry_seen，不假称析构已完成。缺构造记录（环覆盖/未采集）标为None，不猜测世代。该关联仅端内、仅本快照，不是双方共享对象ID。

隔离自测候选 `log/re_candidates/factory_ring_lifecycle_selftest_20261113/gamemd.exe` SHA256 b6fbcbcb11896df7ec637a03b12fb3efb4acd4bfd89037ab40f5cddf3927497f。实际运行目录 `log/factory_game_startup_eb_dy1wx` PID16196，真实NP2哈希固定a0c23e...4404c9a，采样至3231帧，全部七处挂钩零字节冲突。主机快照155条：构造35、完成33、析构33、Abandon54。四个地址发生重复构造，最多同一地址20次，所有155条都有关联到保留构造记录；这直接证明只用指针会串联多个对象生命周期。没有restart事件，仍不覆盖人类生产队列路径。

同一场景游戏进程自行写出自测文件 `WAW_FACTORY_00003F44_00DD6F8F.bin`，135232字节/保留3条/selftest=true，解码正确。对应只读内存快照和startup_result均保留在该目录；不能当自然失步事件。解码器新增构造缺失、同地址再构造和析构内部调用关联测试，全部五组测试通过。未把该功能称为跨端因果复盘；还需House/registry状态、请求结果、网络事件和首次CRC证据。生产EXE未修改。

### 可读生命周期报告与保守配对

新增tools/report_factory_ring.py，直接解码bin，生成Markdown及JSON伴随报告，保留原始文件SHA256。按观察到的构造世代统计操作/空产品/地址复用，显示缺少构造前史、满环覆盖风险；不将空产品判为异常，不将缺析构判为泄漏。restart前后只在保留构造ID和同caller、按嵌套栈顺序匹配时配对；缺构造记录绝不靠地址猜配。出口EAX标为原始值，请求是否执行保持unknown。人工有效配对两组、缺构造拒绝配对两条检查通过。

实际155条快照报告：log/factory_game_startup_eb_dy1wx/lifecycle_report_v2.md及.json，frame55..3625，35次构造、54次Abandon、33次完成、33次析构，构造前史未知0；没有restart事件，报告明确显示配对0，不扩大场景覆盖。最初报告lifecycle_report.md保留作为旧输出。报告输入是主机读取的selftest标记内存快照，不是自然失步文件；报告正文明确这一限制。未新增游戏代码修改或宣称根因已找到。

### CRC 不等分支记录原型（未集成候选）

复用已有audit_sync_binary和Frida记录证据，再直接核验当前PE：64C6F0 `CMP EDX,ESI`，64C6F2 `JNE 64CC61`，相等落到64C6F8。EDX为local CRC，ESI为收到的CRC，事件地址8B4204+3*EAX，事件帧位于+3；这些语义来自既有接收路径分析，不是仅凭寄存器名称推断。

新增tools/prototype_crc_mismatch_ring.py，完整重放CMP，equal分支直接续接原地址；unequal分支保存现场，调用内部ring writer记录kind7专用布局（frame/kind/reserved0/localCRC/remoteCRC/eventAddress/eventFrame），恢复后跳原64CC61。没有写游戏CRC或网络事件。Unicorn四组equal/unequal（含FFFFFFFF）对照通过，核对原分支目标、所有通用寄存器、ESP、EFLAGS及仅不等时记录；证据log/re_crc_mismatch_ring_20261113.json。

重要格式边界：kind7不是Factory结构，尚未接入PE或文件解码。现有decode_factory_ring改为拒绝所有未知kind，避免把CRC解释成Object/队列数；新增kind7拒绝测试，全部六组解码测试通过。未来集成必须扩展格式分派并同步报告，不可只加hook。当前仍缺sender/type/delay、source_frame计算、首次不等锁存、前史事件与转储触发；不称已经记录首次网络分歧。

### CRC 独立格式与延迟来源解码

新增 `tools/decode_crc_mismatch_ring.py`：CRC记录使用独立magic `WAWCRNG\0`，32字节槽不再复用Factory字段，包含 sequence/frame/local_crc/remote_crc/event_address/event_frame/kind7/sender/event_type/delay。解码计算 `source_frame=(event_frame-delay) mod 2^32`，校验容量、槽序、序号、长度和kind；普通Factory解码器继续拒绝kind7，避免格式串读。

新增 `tools/test_decode_crc_mismatch_ring.py`，覆盖CRC字段、sender/type/delay、source-frame计算、坏kind和截断拒绝，测试通过。该格式仍是设计/解码层，尚未写入PE候选；已有 `prototype_crc_mismatch_ring.py` 的机器码原型仍只填旧的8DWORD布局，必须在集成时同步扩展writer，不能把新解码器用于旧原型输出。

当前静态证据确认：64C6F0比较local EDX与event CRC ESI；失配分支从64CC61开始。事件记录基址为8B4204+3*EAX，event_frame位于+3，delay位于record+0xD，sender位于+2，event type位于record起始；这些来自既有audit_sync_binary和frida probe。source frame只能是端内诊断对齐键，不是跨端对象身份。仍未产生真实网络失步，未接入候选或玩家版本。

### CRC 独立环形格式已具备生成/解码往返

`decode_crc_mismatch_ring.py` 新增 `encode(records, capacity, source, sequence)`，严格写入WAWCRNG v1布局：7个DWORD加4个字节组成32字节槽，支持保留尾部、槽位覆盖和序号回绕。测试新增10条输入压入4槽、非零序号、事件地址字符串和event_frame回绕，解码后确认只保留最后4条、来源哈希、source_frame计算均正确；CRC解码测试共3组通过。

该数据层实现尚未接入机器码。已有 `prototype_crc_mismatch_ring.py` 仍是旧Factory writer形状的原型，不能用新解码器读取；只有后续专门的CRC writer完成后才可接入PE。这样保留格式边界，避免看似“已有记录”却字段错误。尚无真实网络失步样本，未改变生产EXE。

### CRC 机器码 writer 桥接验证

新增 `tools/prototype_crc_writer.py`。它从CRC比较现场模拟取值：EAX为事件索引、EDX/ESI为本地/远端CRC，从8B4204+3*EAX读取事件帧、发送方、类型和delay，打包为一个辅助DWORD，调用现有通用EXE环形writer。实际槽布局为 sequence + frame + kind7 + local + remote + event address + event frame + packed aux，共32字节；这解释了为什么不能把7个普通DWORD直接塞进32字节槽。

Unicorn两例（事件索引5/37，CRC边界值、event_frame 32位回绕）通过，解码器得到正确frame、local/remote、event地址、sender=4、type=7、delay=19和source_frame。结果 `log/re_crc_writer_bridge_20261114.json`。同时修正CRC解码器序号/掩码括号，新增encode/decode格式往返测试，CRC测试3组、Factory测试6组均通过。

该桥接仍是合成代码，未接入64C6F0、PE候选、SYNC转储或真实网络；未实现首次失配锁存。生产EXE未修改。
