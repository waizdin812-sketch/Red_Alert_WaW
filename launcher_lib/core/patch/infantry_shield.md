# Infantry Shield

## MIX 配置与收尾验证（2026-11-21）

运行时在步兵类型读取 INI 时缓存配置，使用引擎传入的 INI 对象；不自行打开磁盘上的 rulesmd.ini。后续地图覆盖未指定字段时保留已读取值。配置应写入 MIX 内 rulesmd.ini：

```ini
[General]
InfantryShield=no
InfantryShieldPercent=40
InfantryShieldCapacity=100

[E1]
; 单位必须显式启用；未配置时默认关闭
InfantryShield=yes
; 可选：覆盖全局数值
InfantryShieldPercent=30
InfantryShieldCapacity=160
InfantryShieldAnimation=WAWSHLD
```

`WAWSHLD` 必须登记到 rulesmd.ini 的 `[Animations]`，artmd.ini 配置与 WAWSHLD.shp 一并放入 MIX。
资源工具：`tools/install_infantry_shield_resources.py expandmd99.mix --trigger 30 --capacity 160`。工具创建备份后原子替换，不改动其他成员内容，并按引擎要求排序 MIX 索引。

已修复资源写入器误判 `[Section] ; 注释` 的问题；此前参数会落到后续错误节，导致引擎继续使用默认值。已添加回归测试。

本轮测试移除了测试目录中的散装 rulesmd.ini、artmd.ini 和 WAWSHLD.shp，仅使用 MIX：

- 30% / 160：125 血步兵在 38→37 血激活，30 点伤害不扣血，再受 150 点伤害后为 17 血。
- 40% / 100：51→50 血激活，30 点伤害不扣血，再受 90 点伤害后为 30 血。
- 破盾后观察 300 帧不重新生成；各轮结果后继续观察 5 秒，无新 except.txt。
- 临时 EXE 验证安装、重复安装、移除、重新启用均成功。
- 资源回归测试 3 项通过。
- 新增移动检查：带盾步兵移动 181 帧后仍保有护盾动画及完整的 100 点耐久，随后吸收与破盾检查通过，无新 IE。报告：`.temp/infantry-shield/mix-runtime-40-100.json`。

## 最终接入与新增测试

补丁 ID 为 `infantry_Shield`，已加入启动器默认 patch_list 与已有用户配置的一次性迁移（revision 8）。正式根目录 EXE、expandmd99.mix 和 src/user_config.json 已部署。默认 40% 血触发、100 点护盾耐久；每个步兵一生触发一次，未耗尽时无时间限制，破盾后不重生，治疗不补盾。一击致死不复活；溢出伤害继续扣血；IgnoreDefenses 伤害绕过护盾。

素材是 48×64、16 帧蓝色球形能量护盾，art 使用 Translucency=50。实际窗口截图确认半透明护盾覆盖步兵；SHP 从 MIX 加载。无伤等待 1401 帧后护盾仍在。截图：`.temp/infantry-shield/game-window.png`。

存档已序列化激活状态和剩余耐久。实际保存剩余 70 点盾并重新启动读档，再受 60 伤害不扣血，再受 20 伤害只扣 10 生命，测试通过。**带此补丁保存的游戏须启用同一补丁读取，存档格式与未启用时不同。** 早期读档测试的 IE 已修正，后续复测无新 IE。

正常武器交战测试通过：敌方连续开火，步兵血量 51→35 后触发护盾，持续吸收伤害，耗尽后才继续扣血。最新 payload 在 MIX 素材修正后再次通过正常交战。分场景报告：`.temp/infantry-shield/validate_infantry_shield*.json`。

正式 MIX 备份：`.temp/infantry-shield/resources-backup-20261121-105629-967939/expandmd99.mix`。EXE 与配置备份在 `.temp/infantry-shield/install-backup-*`；恢复 EXE 时选第一次部署前备份。运输、隐身、连续场景和多机同步未做专项覆盖，联机参与者需保持补丁与 INI 一致。

## 无点号字段与 SHP 动画

推荐使用 InfantryShield、InfantryShieldPercent、InfantryShieldCapacity、InfantryShieldAnimation。InfantryShield 支持 yes/1/true/on 和 no/0/false/off，不区分大小写。旧带点字段继续兼容，同一配置段中新字段优先；单位段覆盖 General 中的默认值。

InfantryShieldAnimation 填写已注册的动画 ID，不带 .shp 后缀，默认 WAWSHLD。动画须注册在 rulesmd.ini 的 Animations 列表中，并在 artmd.ini 有对应动画段。该动画段的 Image 填 SHP 文件名去掉后缀后的名称；例如动画 ID MYSHIELD 配置 Image=MYSHLD 时，使用 MYSHLD.shp。资源须处于游戏实际加载的位置，动画帧号与调色板设置须匹配素材。完整示例见 PATCHES.md 的步兵护盾部分。
