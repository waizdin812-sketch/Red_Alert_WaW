# gamemd 多核改造实验

安装、启用、验证与卸载请看[使用说明](使用说明.md)。

2026-11-25 已合并同步、距离和候选格几何计算的线程池，修复几何边界与统一关闭逻辑。当前构建、测试和分规模耗时见 [多核优化记录](OPTIMIZATION.md)。下文的 11 月 24 日测量使用历史候选 DLL。

状态：进行中。同步计算 Windows x86 候选 DLL 已编译，机器码对照及 Wine 独立线程测试已通过；未进行原生 Windows 或游戏内验证，未修改根目录 gamemd.exe。距离计算扩展的独立验证见 distance_integration.md；不能将独立计算内核当成已接入游戏的功能。

2026-11-24 距离扩展实验：独立 x86 DLL 的原指令数值对照、五轮 Wine 四线程生命周期测试通过，但相对原 EXE 更慢（16384 条：224.6 → 562.3 微秒），因此不接入游戏。详见 distance_integration.md 和 runtime-results/20261124-124157-distance-smoke.json。当前有效游戏覆盖范围未因此扩大。

目标仍是实际引擎计算使用多个核心，并验证与现有补丁兼容、游戏结果一致、后期性能改善。线程亲和性解除、空线程及本目录测试库均不算完成。

## 当前依据

- 当前 EXE SHA-256：6106557fab93c9be51e8d160a76d09be0befaa2c929e23ef94f81232b062fdc5。原件已逐字节备份到 backup 子目录。
- CnCNet-Spawner-NP2.dll 当前有 149 个注册 hook；此前删除的生产许可注册不应重新引入。
- 逻辑入口 0x55AFB0 已跳转到步兵护盾补丁；自动索敌入口 0x6F7CA0 已跳转到中立目标补丁。不能用原版入口字节直接覆盖。
- 自动索敌存在共享随机数调用。单位 AI 全部并行尚无安全依据。
- 同步校验 0x64DAB0 起前三段循环，到 0x64DCB3 前，读取三个数组中的坐标与朝向，按顺序累积到 0xAC51FC。朝向助手 0x4C93D0 读取帧号 0xA8ED84。
- 同步函数后半段包含虚调用和随机数调用，必须保留原执行顺序。

## 新增计算原型

sync_snapshot.py 是提取计算的参考实现；sync_worker.cpp 是持久线程池原型，各线程处理不可变快照的独立贡献值，调用线程按原顺序合并。此时主线程必须保持相关游戏状态稳定，或提供完整快照。

test_sync_snapshot.py 在 Unicorn 中执行当前 EXE 的真实指令作为独立对照，覆盖：

- 朝向插值、16/32 位溢出、负数除法、计时器边界。
- 三段循环的顺序、零对象、主/次朝向。
- 1/2/4 工作线程切换及持久线程池重复调用。
- 实际执行样本的写地址只落在栈、输出或原校验累加器中。该动态检查不是对所有输入的形式化证明。

Linux 测试库 build/libduohe_sync.so 仅用于算法验证，不能给 Windows 游戏加载。

当前 Conda 环境的 libstdc++ 过旧，测试使用系统编译器对应的运行库，仅影响该进程：

    env LD_PRELOAD=/lib64/libstdc++.so.6 python -m pytest -q tools/duohe/test_sync_snapshot.py tools/duohe/test_audit_and_profile.py
    env LD_PRELOAD=/lib64/libstdc++.so.6 python tools/duohe/benchmark_sync.py

sync_benchmark.json 是合成快照、连续内存复制和计算内核的测量，不包含真实游戏对象采集、hook、其余游戏逻辑，不能作为游戏加速结论。

本轮测量中位数（单线程 / 四线程，微秒）：1,000 对象为 25.898 / 28.757；10,000 对象为 208.830 / 181.243；100,000 对象为 1974.721 / 437.108。不同采样波动很大，不能可靠归因于并行化；小批次已经出现负收益。结论：只保留实验原型，不部署，不把这些数字标记为游戏加速。实际热点和收益仍待证实。

## 后续必须完成

1. 获取实际后期场景的 CPU 热点比例；确认同步计算是否值得并行，否则换到经测量证明的热点。
2. 审查快照采集成本、对象生命周期及采集期间一致性。
3. 同步计算的 x86 DLL、签名校验和候选接入已实现；仍需验证实际注入环境和退出生命周期，不能在 loader lock 下等待线程。
4. 校验原程序与并行版的实际游戏结果、同步校验和异常行为。
5. 相同场景测量帧耗时与线程 CPU 使用，验证收益超过噪声，再考虑正式启用。

根目录文件在这些条件证明前不替换。所有试验代码、报告和产物保留在本目录。

## Windows 候选构建

build_windows.py 使用本目录固定版本 llvm-mingw 工具链，校验其下载 SHA-256 后编译 x86 DLL 和独立加载测试程序。工具链版本和来源记录在 build/windows_build.json 中；该清单只有构建成功才生成。

sync_adapter.cpp 声明一个 Syringe 注册点 0x64DAC8，长度 6 字节。当前测试版握手只检查接口结构和注册点数量，允许不同 EXE 文件指纹；运行时再次验证候选循环与朝向函数的指令字节。明确启用后，采集三个数组的不可变快照，四线程计算各条目的贡献值，游戏线程按原顺序归并并继续执行 0x64DCB3 的原逻辑。随机数和后半段虚函数调用未移到工作线程。

duohe.ini 默认 EnableSyncPrefix=0。小于 4096 条目的候选路径仍执行原逻辑；该阈值尚未通过实际游戏测量确定。DLL 不自动复制或安装到根目录。

静态全局线程池已改为显式生命周期：sync_initialize / sync_shutdown。关闭会等候已进入的计算完成，然后通知和回收工作线程。必须在 DllMain 之外调用关闭，且在 FreeLibrary 前完成。windows_worker_smoke.cpp 用于验证真实 Windows 加载、四线程计算、关闭和卸载；尚未运行时不能把编译成功当作其通过。

候选测试：

    python -m pytest -q tools/duohe/test_windows_worker.py

这会检查 PE 架构、依赖、Syringe 注册、EXE 握手，并用 Unicorn 执行所生成 DLL 的 x86 计算内核，与当前 gamemd.exe 原始代码对照。Unicorn 不能替代 Windows 加载器或实际游戏联机验证。

已生成 build/duohe_sync_candidate.dll：Machine=0x14C，导出包含接入回调及生命周期函数，导入仅 msvcrt.dll 和 KERNEL32.dll。实际对该产物执行了六组检查：导出依赖、注册点、握手拒绝错误版本、禁用路径保留分支/寄存器、200 组 x86 内核对照、4500 对象启用路径的采集和写回。最后一项的 WinAPI/分配器/工作线程入口由测试替代，不能证明真实 Windows 多线程集成；原生线程池另有 Linux 测试。精确产物散列与验证范围见 windows_progress.json。

此前 Linux 工具链/原程序对照/备份等测试共 11 项通过。同步候选已在便携 Wine 10.0 WoW64 中通过五轮加载、四线程计算、显式关闭与卸载，报告为 runtime-results/20261124-013433-smoke.json；这仍不是实际游戏证据。

## 隔离运行环境

系统包源无 Wine 后，改用固定版本的便携 Wine 10.0 amd64-wow64（Kron4ek/Wine-Builds 构建）。归档、解压脚本、运行库和配置目录均在 tools/duohe 下。prepare_wine.py 校验归档 SHA-256，并限制解压路径；runtime/wine_manifest.json 仅在提取完成后生成。

run_wine_smoke.py 在 runtime/prefix 中执行 build/duohe_worker_smoke.exe，逐次记录产物哈希、进程号、退出码、日志和已完成轮数到 runtime-results。脚本等待具体子进程退出，不能因观察超时重启已有测试。

    python tools/duohe/prepare_wine.py
    python tools/duohe/run_wine_smoke.py

通过条件为退出码 0，且五轮加载/四线程计算/关闭/卸载均完成。即使通过，也仅证明这一组 Windows 二进制在 Wine 中能实际运行；不等价于原生 Windows 游戏、联机同步和性能验证。

audit_sync_callers.py 找到当前 EXE 两个直接调用点 0x64731C、0x647684，结果保存为 sync_callers.json。静态调用点不等于运行热点，也不证明该计算在后期占用足够多的帧时间；此项仍需实际场景测量。
