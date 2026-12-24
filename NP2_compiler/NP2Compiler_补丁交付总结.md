# NP2Compiler 当前补丁清单与使用说明

NP2Compiler 以程序内置的 NPSE 2.0 #359 `gamemd.exe` 为基础，导出带所选补丁的新 EXE，并可写入 1–4 位数字版本号。改动规则文件后需要重新开始游戏，才能确认相关规则效果。

本轮九项规则的测试版与验收范围见 [#5903 记录](../docs/TODO/20261223_NP2规则与战斗行为.md)。要使用新增选项，请从更新后的源码启动或重新打包桌面程序。仓库内既有 NP2Compiler.exe 未更新。

## 使用方法

1. 启动 `NP2Compiler.exe`。
2. 在“修复 BUG”和“新增功能”两栏中勾选需要的项目。选项默认状态由“恢复默认勾选”载入，也可以点“取消勾选”后重新选择。
3. 输入版本号并点击“导出 EXE…”，选择输出位置。
4. 将导出的 `gamemd-版本号.exe` 放到游戏目录，并按原有方式启动游戏。游戏目录仍需保留原本使用的 Bink 视频 DLL。

选择“AI 堵车恢复”时，编译器会自动加入它依赖的“电脑玩家行为与防堵车修复”。选择“动画修复旧逻辑”时，不能同时选择“动画生成步兵归属”或“延迟伤害归属”。

`PromotedSound` 由导出的 `gamemd.exe` 原生实现，不需要 Ares DLL。单位或建筑类型段设置 `PromotedSound=EVA_Name`，值为 `eva.ini` 中的语音 ID。

## 你提出的 21 项

| 序号 | 需求 | 当前状态与编译器选项 |
|---:|---|---|
| 1 | 建筑转换单位与生产菜单修复 | 已接入“建筑转换单位与生产项”（`building_unit_change`）。支持 `UnitChangeTo.源单位=目标单位` 和 `ProductionChangeTo.源单位=目标单位`。payload 已在目标机重建并通过导出/撤销测试，移动单位和联机游戏内验收仍待完成。 |
| 2 | 时空军团兵进入步兵坦克 IE 修复 | 已接入“时空军团兵进入步兵坦克修复”（`temporal_legionnaire_ie`）。 |
| 3 | 寄生定住后自动取消选中 | 已加入“寄生定身取消选中与 CanDecloak”（`paralyze_deselect`）。`Paralyzes=32767` 只清除玩家单位的当前选择状态，单位仍可手动重新选中。同一补丁的受击入口支持 `CanDecloak=no`，默认值保持 yes。已通过 #359 镜像安装、复核和撤销测试，游戏内混编队移动仍待验收。 |
| 4 | 国家防御建筑出厂老练 | 已接入“国家防御建筑老练等级”（`veteran_defenses`）。在国家段设置 `VeteranDefenses=GAAAGUN,NASAM`。 |
| 5 | 升级超武隐身免疫 | “免疫隐身升级”使用单位或建筑段的 `ImmuneToCloak=yes`，阻止升级超武和工具箱赋予隐身。 |
| 6 | 防御塔击杀赏金 | “防御塔与平民赏金”按建筑的 `GetsBounty`、`VeteranGetsBounty`、`EliteGetsBounty` 结算。 |
| 7 | 平民单位死亡赏金 | “防御塔与平民赏金”允许受害平民类型设置 `CivilianBounty=yes`，默认 no。攻击方仍须具备赏金资格。 |
| 8 | Warhead `CanDecloak` | 已并入 `paralyze_deselect` 的受击入口。Warhead 段设置 `CanDecloak=no` 时跳过该次受击破隐，缺省为 yes。 |
| 9 | `AutoLoadUnit` | 已接入“运输单位自动装载乘员”（`ini_auto_loading`）。使用 `AutoLoad=yes` 和 `AutoLoadUnit=2TNK,2TNK` 等规则。 |
| 10 | 防空武器攻击地下单位修复 | 已接入“防空武器地下目标修复”（`aa_underground_target`）。与 Ares 自定义升级语音组件有 Hook 冲突，不能同时启用。 |
| 11 | 五连发空袭中途切换目标 | “战机扫射换目标重新接近”在第 2 至 5 发的扫射状态换目标时重走接近流程。 |
| 12 | EMP 时停止载员射击 | “EMP 停止载员射击”读取 EMP 弹头的 `PassengersEMP=yes`，默认 no。仅在载具的有效 EMP 期间限制开放式载员开火。 |
| 13 | 断电后继续使用雷达 | 已接入“断电后继续使用雷达”（`no_power_radar`）。建筑段需同时设置 `Radar=yes` 和 `NoPowerRadar=yes`。 |
| 14 | 坦克碉堡收起时移出乘员 | 已接入“坦克碉堡收起时弹出乘员”（`bunker_undeploy_eject`）。调用原生卸载逻辑将乘员移至附近可用格，尚未完成游戏内专项验收。 |
| 15 | 超武费用、次数与难度限制 | 当前没有已完成补丁，未加入编译器。 |
| 16 | 单独设置载员射击加成 | 已接入“载员与坦克碉堡独立加成”（`container_weapon_bonus`）。容器可设置 `OpenToppedRangeBonus`、`OpenToppedDamageMultiplier`；乘员可用 `OpenToppedBonus=no` 关闭加成。 |
| 17 | 单独设置坦克碉堡加成 | 已接入“载员与坦克碉堡独立加成”（`container_weapon_bonus`）。碉堡可设置 `BunkerWeaponRangeBonus`、`BunkerDamageMultiplier`、`BunkerROFMultiplier`；坦克可用 `BunkerBonus=no` 关闭加成。 |
| 18 | 自定义升级语音 `PromotedSound` | 已接入“自定义升级语音”（`promoted_sound`），所有处理写入 `gamemd.exe`。 |
| 19 | `MoveSoundWhenIdle` | 已接入“静止单位移动音控制”（`move_sound_when_idle`）。设置单位段 `MoveSoundWhenIdle=no` 可在静止时停止播放移动音。 |
| 20 | `BuildLimit` Shift 连造数量 | 当前未新增专用补丁。现有 Ares 队列修正是否满足该场景，需要在游戏中复现确认。 |
| 21 | AI 空袭单位停止边移动边攻击 | 当前没有已完成补丁，未加入编译器。 |

## 编译器中其他已接入选项

| 分组 | 选项 | 规则或用途 |
|---|---|---|
| 修复 BUG | AI 长列表读取修复 | 扩展 `AlliedBaseDefenses`、`SovietBaseDefenses`、`ThirdBaseDefenses`、`PowersUnits` 和建筑分组 `PrerequisiteXXX` 等列表的读取空间。 |
| 修复 BUG | 电脑玩家行为与防堵车修复 | 修正多项 AI 行为；作为 AI 堵车恢复的基础补丁。 |
| 修复 BUG | AI 堵车恢复 | AI 地面单位长时间卡住并反复接收命令时尝试临时分散。 |
| 修复 BUG | 隐形传感器残留修复 | 修复移动、显隐或读档后留下的错误传感器覆盖。 |
| 修复 BUG | 磁暴载员射击修复 | 修复乘员开火后载具或乘员销毁时可能出现的崩溃。 |
| 修复 BUG | 心灵探测线绘制保护 | 保护探测线绘制过程中的缓冲区读取。它不等同于“同一 AI 小队共享探测线”，后者目前未实现。 |
| 修复 BUG | 失效 AI 候选状态保护 | 保护 AI 候选评估中的无效单位状态和越界查表。 |
| 新增功能 | 动画生成步兵归属 | 动画段设置 `InfantryFromWarhead=yes`，生成步兵继承弹头来源所属。 |
| 新增功能 | 延迟伤害归属 | 动画段设置 `AnimeFromWarhead=yes`，或武器段设置 `RadFromWeapon=yes`。默认关闭以保留原行为。 |
| 新增功能 | 自定义等效建造条件 | 支持 `GenericPrerequisites` 和 `[General] PrerequisiteXXX` 建筑组，并检查 AI 的前置、`RequiredHouses` 与 `ForbiddenHouses` 限制。 |
| 新增功能 | 建筑插件多目标 | 支持 `PowersUpBuilding=ABC,XXX,YYY`。 |
| 新增功能 | 建筑替换单位图标 | 支持建筑段 `CameoChangeTo.单位ID` 和 `AltCameoChangeTo.单位ID`。 |
| 新增功能 | 仅展示单位图标 | 单位段设置 `OnlyShowCameo=yes` 后保留图标与名称并阻止生产。 |
| 新增功能 | 子阵营猎手单位 | 支持通过 `Hunter` 为子阵营指定猎手车辆类型。 |
| 新增功能 | 分离反隐与反潜 | 支持规范的 `SensorsAntiCloak` 和 `SensorsAntiSub`，默认均为 yes，并兼容旧拼写 `SensorsAnticloak`。隐身场本身不提供敌方视野。非水下目标按当前隐身状态和探测覆盖判定。 |
| 新增功能 | 固定对局随机种子 | 读取 `spawn.ini` 的确定性随机种子设置。 |
| 新增功能 | 跳过启动菜单 | 由启动器指定游戏流程时使用。 |
| 新增功能 | 步兵部署切换类型 | 通过 `InfantryDeployTo` 配置部署后的步兵类型。 |
| 新增功能 | 步兵护盾 | 提供规则可配置的步兵护盾，属于实验功能。 |
| 新增功能 | 建筑增加建造上限 | 通过 `BuildLimitBonus.单位ID` 增加所属方的建造名额。 |
| 新增功能 | 动画修复旧逻辑 | 兼容旧动画处理方式，与两项动画来源归属补丁互斥。 |

文档中的“已接入”表示项目代码和选择界面提供了该选项。除非另有专项测试记录，不代表已经完成游戏内功能验收。
