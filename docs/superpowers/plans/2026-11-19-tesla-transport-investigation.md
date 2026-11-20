# 磁暴坦克载员射击 IE：调查记录（未完成修复）

## 当前结论

用户描述：磁暴坦克在红堡要塞内射击，击杀单位后发生 IE。用户目前没有对应 except.txt，并允许在不能确定原因时直接说明；不要求实际游戏测试。

已经定位禁用射击的规则字段，但尚不能可靠定位本次故障的根因。未新增 patch、未修改默认列表、未修改任何 INI 或原始 gamemd.exe。下述候选故障不能当作已证实的用户故障，不应据此发布默认启用的补丁。

## 禁用开关及如何恢复

仓库规则分析样本 extracted_mix/rulesmd.ini：

| 武器段 | 用途 | FireInTransport=no 所在行 |
| --- | --- | --- |
| TankBolt | 磁暴坦克主武器 | 138983 |
| TankBoltE | 精英主武器 | 140840 |
| SuperTeslaTankBolt | 超级磁暴坦克主武器 | 140867 |
| SuperTeslaTankBoltE | 精英主武器 | 140902 |
| AssaultBoltTank | 磁暴充电副武器 | 139023 |

相关单位：TTNK / TTNKUP / TTNKAI 的 Primary=TankBolt、ElitePrimary=TankBoltE；STTNK 的 Primary=SuperTeslaTankBolt、ElitePrimary=SuperTeslaTankBoltE；Secondary=AssaultBoltTank。

规则作者若要恢复对应武器的载员射击，在游戏实际加载的规则文件（或地图覆盖段）中设置：

```ini
[TankBolt]
FireInTransport=yes

[TankBoltE]
FireInTransport=yes

[SuperTeslaTankBolt]
FireInTransport=yes

[SuperTeslaTankBoltE]
FireInTransport=yes
```

如果也要允许充电副武器，则在 [AssaultBoltTank] 设置同样字段。不要把它写到 [TTNK] 单位段。该设置按武器类型共享，会影响所有使用这些武器的单位；运输工具的 OpenTopped=yes 是另一项必要条件，不能替代武器开关。OpenTransportWeapon 控制武器槽选择，不是本次已发现的禁用开关。

extracted_mix 是分析样本目录，并非已证明的当前运行时规则来源。只改其中的样本未必生效，应修改实际加载的规则源；本次未改写样本或 MIX。以上改动仅解除限制，不能作为崩溃修复，可能再次触发原来的 IE。

## 已核对的二进制线索

目标为当前 NPSE 359 gamemd.exe。EBolt 的 Owner 在 +0x20，Unit 的 ElectricBolt 在 +0x6DC。

- 0x6FD570 / 0x6FD5D1：磁暴电弧初始化及创建调用。
- 0x6FD5F2..0x6FD606：单个 Unit.ElectricBolt 的关联和 EBolt.SetOwner 调用。
- 0x4C2BD0：原生 SetOwner 校验对象类别、存活和 InLimbo 后设置关联。
- 0x4C2856..0x4C287C：绘制时通过 Owner 及虚函数获取发射点。
- 0x4C2C10..0x4C2C22：电弧析构中通过 Owner 清除 Unit.ElectricBolt；0x4C2C19 会写入 Owner+0x6DC。
- Phobos/Phobos/gamemd.edb 第 57 行将 0x4C2C19 关联到未完整独立存在的载员车辆发射电弧后丢失发射者指针等问题。这是相关已知风险，不是本次崩溃地址证据。
- Phobos/Phobos/src/Ext/EBolt/Hooks.cpp 的 EBoltTrackingFixes 使用另一套电弧跟踪与清理机制；不能直接将该复杂改动等同于本次故障修复。

目前缺少能够把“击杀”与以上某个失效环节关联的现场证据或确定性最小复现。尤其不能将用户所述“击杀目标”偷换成“运输工具被摧毁”，两者不是相同触发条件。也不能仅增加空指针检查，就宣称修复悬空指针或整个载员射击流程。

## 继续排查所需证据

优先使用对应故障的 Exception occurred at、寄存器和调用栈，确认故障在电弧创建、绘制、清理，还是伤害/击杀/经验结算路径。也可由能复现同一触发条件的最小测试场景提供等价证据。没有这些证据时不发布猜测性默认补丁，不将调查标记为修复完成。
