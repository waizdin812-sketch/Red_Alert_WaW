# 反隐与反潜分离：证据与实施计划

## 最终验收范围
用户明确要求不做游戏内实际测试，以基础实现、代码逻辑及基础测试作为验收范围。
因此下文的新局、完整存档、联机与性能实测属于可选后续检查，不再作为本任务完成条件。
已完成共享机制核查、可选补丁实现、启动器集成、规则字段说明和基础仿真回归。
最终重新构建 payload 后，组合回归 58 passed, 2 skipped（62.59s）；Python 编译、
git diff --check 通过，发行 EXE SHA256 保持不变。按用户确认的验收范围交付完成。
历史记录中的 active 状态与实机验收要求由本节更新；保留历史记录以便追溯。

## 最新原生路径核查
- 已增加 sensor-separation-runtime-validation.md，包含独立游戏副本、活动规则、四种能力矩阵、邻近强制显形、范围与生命周期、存读档、关闭恢复、联机及性能的具体预期和记录要求。此清单尚未执行，不作为运行通过证据。
- 当前环境复核：TencentOS Server 4.2，PATH 无 wine/wine64，/usr/bin 和 /opt 未发现对应运行入口，DISPLAY/WAYLAND_DISPLAY 未设置，无 Xvfb 和桌面操作工具；真实游戏行为验收仍待可运行的游戏环境。
- 当前 PE 可执行节的直接 rel32 调用扫描得到 19 个 0x4870D0 调用点（按返回地址计）。13 个目标相关查询由 CONSUMERS 分流；0x70D452/0x70D48C 由对象查询入口 hook 提前处理；0x4DEA3D 是传感器计数递减前的保护检查；0x454529 是建筑自身特殊视觉；0x6925D2/0x69272A 由建筑类型（虚函数 +2C == 6）及特殊伪装状态 +6ED == 0F 约束，保留原生行为。
- 补充 6 项边界测试：上述 4 个非目标调用及未知调用保留原生 signed-short 计数查询，不解引用伪目标；类型构造入口清零声呐字段且保留 Sensors 原生写入。6 项通过。
- 另一个格传感器计数直接读取点 0x48682D 属于 CellClass::DrawObjectsCloaked（YRpp 标注 unused），不是目标级查询；已检查其原生 cloak-generator 掩码和 house 参数逻辑，未修改。
- 新增原生基础类型流往返测试：0x410320 保存、0x410380 读取，实际调用 InfantryType 的大小虚函数（0xEF0），仅在 IStream IO 和 swizzle 注册边界提供替身。保存后清零 +0xDF4 再读取，恢复为 0x534E0008，潜艇探测恢复有效。这证明基础流包含配置字段，不等于完整存档链路或实机读档已通过。
- 最新组合回归：test_sensor_separation.py、test_fix_invisible.py、test_default_patch_migration.py 合计 58 passed, 2 skipped（59.71s）；两个跳过项依赖缺失的外部镜像。
- 船舶 CLSID 由 YRpp StaticInits.cpp 的 0x7E9AB0 定位；原生 GetClassID 0x6A3E60 引用该值，所属对象构造代码 0x69ECD8 写入 ILocomotion 虚表 0x7F2D8C。视觉槽 +0x34 为 0x55ABC0（xor eax,eax; ret 8），因此 Foot 包装器回退至 0x703860，不存在船舶视觉探测绕过。新增原生虚表执行测试，视觉相关 6 项通过。
- 完整 sensor_separation 测试：32 passed（41.77s）。
- 新增实际执行 0x6DA3DA 起候选目标转换、坐标与 house 参数准备的用例，核实 ESI 映射，而非仅注入返回地址。
- 新增 0x4DA4E0 Foot 视觉入口的无 locomotor 回退测试；这不证明船舶 locomotor 自己的视觉返回分支。
- 已修复邻近单位借用其他友军声呐强制显形的问题；现在只检查该邻近单位自身能力、范围及对象有效状态。
- 当前 EXE SHA256 仍为 e438cd602f7ad03ea1bec4be9b9ae057766d14d168a6f69e869caed30b5dbf41。
- 游戏新局、存档、联机及性能验收尚未完成，目标保持 active。以下旧测试数量仅为历史记录。

## 需求
在 patch_list 注册独立可选补丁；反隐保留 Sensors/SensorsSight，反潜新增独立字段；更新 PATCHES.md。不得改写发行 gamemd.exe，仅在临时副本验证。

## 已核实证据
- 当前样本既有报告 SHA256 为 0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba；实施前重新核对字节。
- Sensors 在 0x714010 写入 TechnoType+0xC9D；SensorsSight 在 0x7142F5 写入 +0x5F0。
- Foot 传感器加减 0x4DE7B0/0x4DE940 使用 SensorsSight；格计数位于 Cell+0x7C+house*2；0x4870D0 查询该计数。
- 0x703951/0x7039F3 的隐形视觉分支查询上述计数；Foot 先执行 locomotor Visual_Character，必须继续验证潜水 locomotor。
- 本仓库 Ares Hooks.Cloak.cpp 的潜水血条也查询 Sensors_InclHouse；只能作辅助语义证据，不能代替当前 EXE 的路径验证。

## 顺序与验收
- [ ] 对当前 PE 核实潜水视觉、选敌、火控、近距离强制显形路径，保存可重复验证证据。
- [x] 根据完整调用链确定新字段、缺省行为、存档布局与兼容策略，记录具体 hook 签名。
- [x] 先写 CPU 仿真失败用例：仅反隐、仅反潜、同时具备、均关闭；覆盖不同房屋、范围边缘和移动/死亡。
- [x] 实现带完整签名校验、幂等检测和原子写入的可选补丁；验证与 fix_invisible 的双向安装顺序。
- [x] 接入 PatchExe，更新 PATCHES.md 的启用方式、字段示例、限制与恢复行为。
- [ ] 运行回归测试、字节检查和游戏可运行环境下的行为验证，未验证项如实保留。

## 方案细化
补丁名 sensor_separation（可选，默认不启用）；Sonar=no、SonarSight=0 默认关闭，范围接受 1..255 格。目标 TechnoType.Underwater(+D69) 决定探测通道；正常显形、开火和所属可见性仍由原引擎处理。类型 +DF4 为对齐字段，用带标记半径编码，不改变类型或存档大小；构造清零、规则读取设置，原生对象读取按虚槽 +30 返回的完整大小覆盖（InfantryType 0x7EB610+0x30 -> 0x524D50，返回 0xEF0；0x41034F..0x41035E 按该大小写入 stream）。潜水查询遍历原生 Techno 数组 A8EC78，过滤死亡、离图和运输中的单位，按同一 house 的严格圆形范围判断。原反隐格计数保持原生命周期，因此不占用 fix_invisible 的 hooks。

仿真已验证未打补丁同一计数对 Underwater=no/yes 一致；初版能力矩阵、移动、死亡、house、配置边界、幂等与恢复测试通过。新增邻近显形和对象级查询包装器回归正在补齐。

## 当前验收记录
- 新补丁及 fix_invisible、默认配置迁移回归：42 passed, 2 skipped（外部 357 fixture 不存在）；后续新用例仍需跑最终汇总。
- tests/test_patch_failure_reason.py 的 5 项失败已在 git HEAD 原调度器内存加载后复现，同为缺失 mocked PATCHES 项，与新增声呐逻辑无关。
- tests/test_infantry_mobile_deploy.py 另有两项基线失败：当前 fixture 未预装 jump，以及既有 C 源文件与既有 payload source_sha256 不一致。未改动该功能。
- 无 wine/wine64，未执行真实游戏，目标保持 active，不宣称完成游戏行为验收。
- 当前 gamemd.exe SHA256 为 e438cd602f7ad03ea1bec4be9b9ae057766d14d168a6f69e869caed30b5dbf41，mtime 2026-10-20，git diff 无变更；旧报告哈希不能直接充当本次全镜像身份依据。所有修改均对临时副本进行，实际安装以当前签名为准。

最终本轮验证：tests/test_sensor_separation.py 27 passed；相关 fix_invisible/default_patch_migration 组合在新增包装器正例前为 42 passed, 2 skipped。6 个入口和 14 个调用上下文均与当前 PE 匹配，证据 log/sensor_separation_20261119.json。Python 编译与 git diff --check 已执行。未完成实机验收，不更新 goal 为 complete。
