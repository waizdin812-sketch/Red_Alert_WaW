# 步兵 CRC：语义字段与计时规范化

当前 EXE SHA256：`0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`。生产文件未修改。

## 当前调用链

Infantry 虚表 7EB058 的 +34 为 521C90。完整直接 CFG 51 条指令，无截断及未解析跳转。先以原对象调用 Foot 层 4DBAD0，然后顺序提交：

1. 动画序号 +6C4，DWORD helper 4A1D50。
2. 动画计时 +6C8/+6D0 计算所得剩余值，DWORD helper。
3. +6D4，DWORD helper。
4. +6D9、+6DA、+6DB、+6DC、+6DD，依次调用 bool helper 4A1CA0。

本体并非对 6F0 字节整个对象块做 CRC。存档底层原始块覆盖不能自动推导同步校验覆盖。以上也不是整个对象全部 CRC 字段：Foot 调用以及更底层仍需另行审查，不能因本体未提及某字段就断言该字段全局没有校验。

计时计算：若 start != -1，取 frame-start；未到期则提交 duration-(frame-start)，到期提交零。若 start == -1，则直接提交 duration，不是无条件提交零。该分支语义在新增暂停/停止计时器时需要保留区别。

DWORD helper 4A1D50 把四个参数字节交给 4A1DE0。bool helper 从参数低字节判断非零并规范成 1，否则 0，再加入其缓存/CRC 处理。不能把调用前整个寄存器高位也当成 bool 校验数据。

## 原始代码局部执行

`tools/probe_infantry_crc_timer.py` 从 521C9E 执行到 521D2B，排除父层 CRC；执行原始 DWORD、bool 及其 CRC 辅助函数，没有替代函数。观察 hook 只读取调用参数，不改执行结果。6 例全部通过。

在 frame=100 时：start90/duration20 与 start95/duration15 均提交剩余10，得到相同 CRC 累加器和待处理字节；start90/duration10、start80/duration10、start-1/duration0 均提交0且状态相同；start-1/duration20 则提交20，状态与前两组不同。固定其余输入为序号28、+6D4=7、五个 bool=0/1/1/0/1。

记录的是后缀结束处的累加器及缓存状态，不是最终整个对象/帧的 CRC，不是联机运行。

## 父层弹药与装弹计时补查

4DBAD0 先在 4DBAE1 调用 70C270。两个直接 CFG 分别为 226、257 条指令，无截断或未解析跳转；调用体未全部递归。

70C38D 读取实例 +2FC，经 70C396 -> 4A1D50 加入弹药值；70C39B..70C3C1 用 +1FC/+204 和当前帧计算装弹计时剩余值，再加入 DWORD CRC。计算与前述动画计时相同，start=-1 时直接使用 duration。原有弹药与装弹计时确实进入步兵现有父层校验链，不能因为 Infantry 自身后缀没写它们就断言未校验。

`tools/probe_infantry_ammo_crc.py` 执行 70C38D..70C3C6 及原始 CRC 辅助函数，8 例全部通过，无替代函数。相同弹药和相同剩余时间，即使 start/duration 不同，局部 CRC 状态一致；弹药3与4、弹药-1、剩余0/10/20 的所测组合产生不同状态。仍不是完整帧 CRC 或联机验证。

这三个已检查 CRC 本体没有直接读取 +140/+144，暂不能证明盖特状态完整参与校验；70C270 另调 65AB10，且父链含引用对象 +10 虚调用，未展开闭包前不宣称全局遗漏。盖特功能仍需专门审计阶段和值的同步校验，不能套用弹药已校验的结论。

新增证据：`gamemd_foot_crc_body_20261111.json`、`gamemd_techno_crc_body_20261111.json`、`gamemd_infantry_ammo_crc_probe_20261111.json`。

## 继承主链补全与盖特覆盖边界

继续当前 PE 静态跟踪后，CRC 的直接继承调用主链为：521C90 -> 4DBAD0 -> 70C270 -> 65AB10 -> 5B3970 -> 5F6250 -> 410410。各本体分别 51/226/257/41/43/86/15 条指令，共719条记录，每个有界直接 CFG 均无截断及未解析跳转。不是全部递归调用的覆盖统计。

65AB10 校验 +E8 集合计数，遍历 +E4 指向的引用数组，对非空引用取接口标识与运行时类别，加入 CRC。5B3970 提交 +AC/+B0/+B4/+BC/+C0 及 +C8/+D0 计时剩余；5F6250 先进入基础 410410，并校验对象字段、两个非空引用的接口标识等。410410 提交 +10 与 +20 的 bool。上述主链当前均未直接读取实例 +140/+144。

这个范围内已经排除“其实就在某个未看的直接父层本体中提交盖特阶段”的可能，但仍不能宣布全局同步体系完全忽略盖特：引用身份方法、坐标/转换 helper、帧级其他校验器尚未全部展开，更不能由静态主链推出真实联机必然失步。后续纯 EXE 盖特设计应把阶段和值的显式 CRC 纳入待办，并先验证真实帧校验覆盖，避免漏检，也避免以修补 CRC 冒充修复模拟分歧原因。

新增原始证据：`gamemd_radio_crc_body_20261111.json`、`gamemd_mission_crc_body_20261111.json`、`gamemd_object_crc_body_20261111.json`、`gamemd_abstract_crc_body_20261111.json`。

## 纯 EXE 扩展约束

新增部署模式、护盾容量、武器库存和选中槽必须明确加入模拟状态校验；仅保存进存档不够。按字段语义编码，布尔和计时采用确定语义；库存集合采用双方一致的稳定顺序。运行时实例表指针、容器容量、分配器地址等不能直接混入，避免相同模拟状态因本机内存布局不同而产生 CRC 分歧。

CRC 只能帮助发现分歧，不会自动把两端状态同步。还必须保证输入事件、拾取竞争裁决、构造/析构和读档重建的确定性。此处没有新增 CRC 补丁。

证据文件：`gamemd_infantry_crc_slot_20261111.json`、`gamemd_infantry_crc_body_20261111.json`、`gamemd_crc_scalar_helpers_20261111.json`、`gamemd_infantry_crc_timer_probe_20261111.json`。

工具状态：本轮 REA MCP binary_session 再次确认服务可调用、未打开目标，但 Ghidra provider 仍因服务环境未设置 GHIDRA_INSTALL_DIR/JAVA_HOME 而不可用。本轮字节和执行证据来自当前 PE 导出与 Unicorn，不冒称 REA MCP 成功反编译；现有本地 Ghidra 工程仍可独立使用。
