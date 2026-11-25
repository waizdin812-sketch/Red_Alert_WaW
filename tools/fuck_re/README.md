# Fuck_RE 帧历史记录器

当前仍在补齐完整 SYNC 等价覆盖，未达到最终验收。逐项证据与缺项见 COVERAGE.md。

默认记录全部对象，不读取 .temp/RE_Object.txt，不需要单位名单。
正常采集仅写内存环形缓存；RE 时追加写入游戏根目录 DEBUG.txt，Ctrl+L 手动导出。
输出以 [Fuck_RE] HISTORY_BEGIN schema=2 开头，原生 SYNC 报告保留。

## 记录范围

从当前 EXE 原生 SYNC 写入函数的真实指令提取 43 个报告数组（含 Bullet Type's）：单位、步兵、建筑、
飞机及其类型、动画、工厂、弹体、粒子/系统、House、队伍/脚本/触发器、武器/弹头、
Voxel 动画等。另补充 Terrain、Super、Smudge、Wave、Logic Layer 和五个 Map Layer，
完整 55 组清单见 layout.json。分类覆盖不等于原生逐对象 CRC 和全部报告字段已覆盖。

每逻辑帧保存数组顺序、成员地址及每个唯一对象的原生实例字节，包含精确朝向、位置、
目标、任务、血量、动画类型参数、弹体与工厂字段，另有 Scenario RNG 原始状态和当前 CRC。
只读内存，不调用游戏虚函数、RNG、原生报告或对象校验函数，不修改模拟状态。
同一逻辑帧重复渲染不重复采集；RE 若发生在当帧采集前，trigger_frame_captured=0。

## 缓存与限制

目标 64 个逻辑帧，逐帧 XOR 无损压缩，每 16 帧独立关键帧。
候选实现以 64 MiB 为软预算，淘汰时重新建立依赖帧，保留至少 30 个已采集帧；
为维持这个下限可以超过软预算。进程内存耗尽或采集失败仍会导致缺帧，不能保证任意规模对局。
报告明确列出 consecutive、complete_consecutive、depth_ok、capture_complete，
暖机不足 30 帧或有采集 issues 不得视为完整验收。报告另包含实际 first/last/frames、
evicted/rejected、capture_errors/skipped_frames 和每帧 issues。当前/上一原始帧与压缩临时
内存另计，64 MiB 不是进程总内存上限。单帧原始对象约 32 MiB 上限，超限明确计数。

未知补丁 vtable 仅保留 0x24 字节基础身份并增加 issues，不猜测对象大小或调用 Size()。
实例字节含地址、UI/渲染字段与填充，不能直接跨端比较 raw 哈希判断 RE；应按逻辑帧、
类别/数组顺序/类型和 UniqueID 线索对齐后比较语义字段，地址只能用于单端关联。
相邻快照能观察出现/消失、目标和血量变化，不能证明调用顺序、伤害来源或同帧内已消失对象。
对象外动态内存不作通用递归转储，因此这是扩展状态历史，不是完整重放或所有字段写入追踪。

## 解码

    python tools/fuck_re/decode_history.py DEBUG.txt --output decoded-history.json

JSON 保留每帧原始对象、精确朝向状态、单位目标/血量、动画/弹体类型和数组成员列表。
截断块会被拒绝。为避免游戏运行时格式化成本，DEBUG 内保存压缩数据，由工具离线展开。
候选构建还会在导出时直接写出 STATE_FRAME、snapshot、relation=locked_by 等可读行；
它们来自归档帧，不读取导出时的实时对象。朝向包含当前身体/炮塔角度、原生 256 向值及
可读方位，使用归档计时器计算，并与当前 EXE 的实际朝向函数机器码作差分验证。

## 构建

固定 EXE SHA-256：6106557fab93c9be51e8d160a76d09be0befaa2c929e23ef94f81232b062fdc5。
生成器核对完整哈希；Syringe 握手核对 EXE 大小、时间戳、CRC32 和 Hook 数。

    python tools/fuck_re/build.py --compiler <i686-w64-mingw32-clang++路径> --deploy
    g++ -std=c++17 -O2 tools/fuck_re/test_history.cpp -o test_history
    g++ -std=c++17 -O2 tools/fuck_re/test_readable_history.cpp -o test_readable_history
    python -m pytest -q tests/test_fuck_re_history.py

原生报告入口返回 0，由 Syringe 执行原始被覆盖指令，不跳过报告主体。
Windows 独立夹具 test_windows_history.cpp 验证加载、100 帧采集、重复帧、正常不写盘、
模拟 RE 导出、卸载。Wine 独立夹具不等价于原生 Windows 游戏联机、性能和补丁覆盖验收。
