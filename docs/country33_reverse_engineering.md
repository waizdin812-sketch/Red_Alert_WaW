# `gamemd.exe` 第 33 个国家：逆向证据与实现方案

## 当前二进制与证据范围

分析对象为工作区的 `gamemd.exe`，SHA-256：`e438cd602f7ad03ea1bec4be9b9ae057766d14d168a6f69e869caed30b5dbf41`。以下地址为 PE 虚拟地址，使用 GNU `objdump -d -Mintel` 直接反汇编。REA 的 CLI 尚未能运行：`rea-clean/node_modules/.package-lock.json` 缺失，`rea-clean/scripts/rea.mjs` 报告 compiled runtime missing。因此本文不声称已获得 REA Evidence；需要将这些地址用 REA 的 `inspect-with-objdump` / Ghidra provider 复核并继续追踪调用图。

## 已证实的 32 位国家掩码冲突

`INIClass::HouseTypesList`（入口 `0x475150`）读取国家类型数组 Count（`0xA83CA8`），循环取得每个 `HouseTypeClass*`，从对象 `+0xB8` 读取 `ArrayIndex`，以 `SHL EAX,CL`（`0x47518D–0x47519A`）产生掩码，再与调用者传入的 DWORD 做 `TEST`。x86 对变量移位只使用计数低 5 位，故 32 得到 bit 0。国家索引 32 和索引 0 无法区分。

`INIClass::GetAlliesBitfield`（入口 `0x475260`）逐个解析名字，调用 `0x50C170` 获得国家索引，并在 `0x4752B2–0x4752C4` 执行 `SHL EDX,CL` 后累加到返回 DWORD。因此地图 `[House] Allies=` 也有同样冲突。

Ares `Ares/src/Misc/Bugfixes.Buffer.cpp` 在 `0x4750EC/0x475107` 与 `0x47527C/0x475297` 的 hook 扩大缓冲区并重定向 strtok 输入，但没有改变 DWORD 返回类型或移位语义。Ares/Phobos 源码对照还证实以下使用者保留 DWORD 掩码并按国家索引移位：

- SecretLab：`Ares/src/Ext/TechnoType/Body.h` 的 `Secret_RequiredHouses` / `Secret_ForbiddenHouses`；`Ares/src/Ext/Building/Body.cpp` 以 `1u << pOwner->Type->ArrayIndex` 检查。
- 超级武器要求/禁止国家：`Ares/src/Ext/SWType/Body.h` 的两个 DWORD；`Ares/src/Ext/SWType/Body.cpp`、`Phobos/src/Ext/SWType/SWHelpers.cpp` 使用 owner bit。
- 超级武器侧栏国家可见性：`SWTypeClass` 扩展 DWORD；`Phobos/src/Ext/Sidebar/SWSidebar/SWSidebarClass.cpp` 和 `SWColumnClass.cpp` 按当前玩家国家移位。
- `TechnoTypeClass` 的 Owner/Required/Forbidden/Secret 国家条件需继续逐个跟到运行时消费者；现有 YRpp 布局是 DWORD，不能仅扩 parser。

进一步源码调用路径确认：`Ares/YRpp/TechnoTypeClass.h` / `Phobos/Phobos/YRpp/TechnoTypeClass.h` 中 `InOwners`, `InRequiredHouses`, `InForbiddenHouses` 都接收 DWORD bit，并读取 `RequiredHouses`、`ForbiddenHouses` 等 DWORD 字段。Ares `Ext/House/Body.cpp` 的 `HouseExt::FindOwnedIndex` 以 `1u << idxParentCountry` 后调用 `pItem->InOwners(bitOwner)`；`FindBuildableIndex` 通过 `pHouse->CanExpectToBuild(pItem, idxParentCountry)` 继续进入引擎资格检查。故 AI 建造队列及普通生产资格必须列为核心 hook 目标，而不只是 SW/SecretLab。

## 国家表本身与 UI

`HouseTypeClass` 构造函数 `0x5113F0` 初始化对象后，在 `0x5115D8–0x5115E5` 递增全局 Count 并将指针写入动态数组；随后 `0x5115F3–0x511608` 线性扫描数组，把位置存入对象 `+0xB8` 的 DWORD `ArrayIndex`。这段未发现 32 项硬检查。名字查找 `0x5117D0` 也按全局 Count 遍历。因此国家类型对象表与国家索引存储字段本身可超过 31，主要的已证实限制在将索引压成 32 位集合的分支。

二进制的 `HouseTypeClass::FindIndexByName`（`0x50C170`）遍历 HouseType 动态数组 Count（`0xA80238`），比较对象 `+0x15FF4` 的国家名，返回数组下标或 `-1`；没有 0–31 的截断。`HouseClass::FindByCountryIndex`（`0x502D30`）遍历 House 实例数组并比较 `pHouse->Type->ArrayIndex` 与传入索引，国家类型索引参数为完整 DWORD。源码确认 `HouseClass::FindByIndex` 的 0–15 是地图 House slot 映射，语义不同。

Ares 扩展的多人配置结构 `SpawnerConfig::PlayerConfig::Country` 和 `AISlots::Countries[slotIndex]` 使用 `int`；Spawner 将其写入 `Network::PlayerNode::Country`，在这些源码路径没有 5-bit 打包。玩家槽位仍是 8 人/16 起始 House 索引的独立限制。Ares `HouseTypeExt::ExtData::Serialize` 通过 `IStream` 扩展容器保存旗帜、国家 UI 和其他逐国家扩展设置；若新增 sidecar 资格集合，原则上应加入此容器序列化，同时处理版本迁移和静态扩展表保存。上述是源码证据，尚未核实 gamemd.exe 的网络包字节编码或完整存档调用图。

存在一个更窄的已知联机风险：`Ares/yrpp-spawner/src/Spawner/ProtocolZero.cpp` 将当前玩家 `HouseIndex` 强制转换为 `char` 写入事件包。它是 House 实例索引而非国家类型索引，但说明联机协议中仍有窄索引字段；新增国家不能据此直接假设协议已兼容，必须抓包/反汇编确认国家选择同步字段的宽度。

注意 HouseClass 的资格便捷方法本身仍把国家索引压成 DWORD：`Ares/YRpp/HouseClass.h` 的 `InOwners` 用 `1u << FindParentCountryIndex()`，`InRequiredHouses` / `InForbiddenHouses` 用 `1u << Type->ArrayIndex2`。相邻旧版检查代码虽标作 unused，但便捷方法是实际 inline API。`ArrayIndex2` 的语义在 YRpp 中仍标注未知，UI hook 又把它作为下拉项 data；在确认它究竟是类型索引副本、分组索引还是 side index 前，不能将其当成可扩展国家主索引。所有调用这些方法的代码必须纳入审计。

Ares 的国家选择 UI hook `4E3A6A` 按 `HouseTypeClass::Array` 全表遍历、过滤 `Multiplay/UIName`、按扩展 `CountryListIndex` 排序后加入 ComboBox；未见固定 32 项容器。五个 `HTExt_Unlimit` hook（`4E3792, 4E3A9C, 4E3F31, 4E412C, 4E41A7`）跳过国家选项 INI 数值校验；以 `0x4E3792` 为例，原码将读取值限制为约 `[-3,99]`，是列表排序索引范围，不是国家数量。

应与国家类型区分的其他容量：`TauntDataStruct` 的 `countryIdx` 是 4 位（最多 16）；`ScenarioClass::HouseIndices[16]` / `HouseClass::FindByIndex` 是起始位置到 House 实例的映射，不是国家类型表容量；`HouseClass::Allies` 是每个 House 实例一位。`Prerequisite.StolenTechs` 0–31 是偷科技槽位限制，不是国家数。

全量 `objdump` 中还出现大量 `AND reg,0x1F`，但不能按常数直接归因于国家上限。已抽查的 `0x43DFEB`, `0x458883`, `0x46805A`, `0x4CF647` 都先从坐标/Cell 记录右移 10、加一、再除二后取低 5 位，属于地图扇区/坐标压缩；`0x41493E` 位于绘制路径。它们不是国家索引消费者，不能作为第 33 国限制证据。

## 第 33 国实现建议

不要改变原版对象布局、`DWORD` 字段宽度或既有索引 0–31 的 ABI。由扩展 DLL 引入 sidecar 国家集合，例如 64 位或动态 bitset，key 使用原版 `HouseTypeClass*`/稳定国家 ID：

1. Hook `HouseTypesList` 与 `GetAlliesBitfield` 的 parser，分别解析成扩展集合；为兼容原代码，返回 DWORD 只保留 0–31。对索引 32+ 必须让所有查询消费者走 sidecar。
2. Hook 所有 Owner/Required/Forbidden/Secret、SecretLab、SW 与 SW sidebar parser、序列化及读取路径。对默认全允许掩码也要正确初始化扩展位；旧 DWORD 字段继续服务旧代码。
3. Hook `TechnoTypeClass::InOwners/InRequiredHouses/InForbiddenHouses` 对应的所有引擎调用点，或 hook 一个统一 owner-eligibility helper 并改造 `HouseClass::CanExpectToBuild` 与 Ares AI 入口；Ares AI `FindOwnedIndex` / `FindBuildableIndex` 已证实会先压成 DWORD。覆盖单位/建筑可建条件、生产队列、SecretLab、SW，并修正 `1u << countryIndex` 前端调用。此资格链证据目前来自 Ares/Phobos 源码，而不是该 gamemd.exe 的调用图。
4. 修复 `TauntDataStruct` 的 4 位国家槽：可让国家 32+ 使用独立 taunt 路由表，不能继续直接索引原 4 位字段。
5. 审计并扩展国家序列化、checksum、地图读写、存档、Spawner/联机协议。需维持旧版本协议拒绝或显式协商新能力；不能把 32 位掩码直接塞进现有网络/存档字段。
6. 若将来要支持多于 64 国，sidecar 使用动态 bitset，避免再次固定上限；第 33 国最低可用方案用 64 位集合即可。

## 还需完成的逆向工作

### 最小可实施 hook 矩阵

| 层 | 已知入口/证据 | 第 33 国处理 |
|---|---|---|
| INI 国家条件 | `0x475150`, `0x475260` | 保留旧 DWORD；另存扩展 bitset，并记录 32+ 是否出现在原始键值 |
| 类型资格 | `TechnoTypeClass` 的 `InOwners/InRequiredHouses/InForbiddenHouses`，`HouseClass.h` 内联方法 | 统一改为按 `HouseTypeClass*`/sidecar 判断；禁止让 32 再进入 `1 << index` |
| 建造/AI | Ares `FindOwnedIndex`, `FindBuildableIndex`, `CanExpectToBuild` | 先验证父国家 `ArrayIndex` 与 `ArrayIndex2`，再替换 owner 测试 |
| SecretLab/SW | Ares `Building/Body.cpp`, `SWType/Body.cpp`; Phobos SW helpers/sidebar | 扩展 required/forbidden 集合，默认全允许也要扩展到 32+ |
| UI/随机 | `4E3A6A`, `69B774`, `69B670` | 动态数组遍历可复用；检查 ComboBox item data 是否仍只接受旧索引 |
| taunt | `752BA1`, `TauntDataStruct.countryIdx:4` | 32+ 走独立 taunt 表/路由，不能复用 4-bit 字段 |
| 存档 | Ares `HouseTypeExt::Serialize`, HouseType/House SaveLoad hooks | 给 sidecar 加版本号、按国家 ID 保存，旧存档缺省为空 |
| 联机 | Spawner `PlayerConfig::Country` 为 int；`ProtocolZero` 有 char HouseIndex | 反汇编/抓包确认国家选择字段；双方能力协商，不兼容则拒绝连接 |

### 推荐的数据模型

不要把第 33 国编码成 `1u << 32` 后再截断。为每个规则对象维护两个值：原版 `DWORD legacyMask`（仅保留索引 0–31）和扩展 `CountrySet extendedMask`（至少 64 位，或动态 bitset）。解析器先按国家 ID 查找 `HouseTypeClass*`，将索引小于 32 的项写入 `legacyMask`，将所有项写入 `extendedMask`。运行时判断统一使用：

```cpp
bool AllowsCountry(const RuleSet& r, const HouseTypeClass* country) {
    const int i = country->ArrayIndex;
    if (i >= 0 && i < 32 && r.legacyMask & (1u << i)) return true;
    return r.extendedMask.test(country); // 32+ and any sidecar-only entry
}
```

`-1`/`0xFFFFFFFF` 的原版“all countries”默认值必须映射为 `extendedMask = all currently loaded playable countries`，而不是只设低 32 位。禁止原版查询函数继续接收第 33 国的合成 DWORD；在 hook 边界传递 `HouseTypeClass*` 或稳定 ID。

建议的落地顺序是先实现单机规则资格和 Allies 解析，再加入 UI/taunt，最后才启用存档与联机。每一步都要保留旧配置回归测试：仅有 0–31 国家时，新路径的结果必须逐项等于原版。

- 用成功构建的 REA 在同一 SHA-256 二进制上建立 Evidence，导入 `0x475150/0x475260/0x5113F0/0x5117D0`、`0x50C170` 和上述 Ares hook 点，追踪 xrefs/callers。
- 搜索国家索引进入 `1 << index`、位域、byte/nibble pack、固定查表的全部用法，重点 TechnoType parser/消费者、House ownership、AI trigger、sidebar、country selection、taunt、save/load/checksum 与网络 packet。
- 通过运行时 hook 验证第 33 国可以在单机地图中作为 playable country 被选择、创建 House、加载 Allies 列表、满足建筑/单位/SW 限制，并存档后重载；多人需双方支持扩展协议。

