# 机场受击实测与因果链基线（2026-10-28）

## 已验证的结果

目标仍为多端 RE 根因定位。当前是局部 progress，goal active，未复现玩家历史 RE。
在现有隔离目录 `D:/wenjian/moxing/qt5/waw-re-validation-20261027-gated3` 中，已两次观察到六辆 HTNK 攻击无飞机的 GAAIRC：

- `docs/re-airfield-combat-commanded.json` / `...-validation.json`，capture `capture-73c5ccd9791f`：650264 条；0 dropped/probe errors，trace issues=[]。
- `docs/re-airfield-combat-radio-baseline.json` / `...-validation.json`，capture `capture-092e7ef99aa2`：461733 条；0 dropped/probe errors，trace issues=[]。
- 两次均在第60帧由明确标记的测试干预下达六组 `SetTarget(GAAIRC)` / `QueueMission(Attack,true)`，六组返回均显示目标正确、当前任务1。
- 第68帧开始受击，74次 Building.ReceiveDamage 的攻击者均来自上述六辆坦克；每次对应的 DamageArea source 与 attacker 指针一致，返回配对及线程一致。
- 入口血量从2500下降，最后一次受击前28；伤害返回计数：1为71次、2和3各1次、4为1次。第二次第851帧记录到建筑删除入口，血量0。此为受击到死亡的实测链，未确认任何 RE 原因。
- 第二次捕获74次 radio 容量读取，容量均4；296次候选读取全部空指针；74次 base damage 返回。没有假装存在停机飞机。
- 第三次 `re-airfield-combat-archived-baseline.json`（capture-1f0026e4eec6）511533条，74次受击，0 dropped/errors、链校验issues=[]，配置恢复/进程清理通过。但归档源码用write_text发生Windows LF→CRLF转换，原始文件SHA与manifest不符，配置SHA匹配。此文件保留原样，不谎称字节归档通过；已改用write_bytes，并给controller测试加入真实文件SHA检查。

完整原始日志及输入副本在各 capture 目录；仓库中 JSON 为可复查的摘要。原游戏 EXE/配置未改、历史 ZIP 未删、未提交/推送，dirty rea 子模块未触碰。每次测试原始 spawn.ini/spawnmap.ini 均逐字节恢复并校验哈希，自有进程清理为空。

## 为什么此前的场景没有生效

不能把“有 Building.ReceiveDamage 回调”当作“机场被攻击”。早期 `no-aircraft` 输出曾按任意伤害返回成功；后续收紧了判定，旧输出保留为失败场景历史。Multi1/Multi2、Americans/Iberia、Player-at-A/B 三种预置归属都没得到目标受击。

静态导出 `map-house-load-ghidra.txt` / `map-building-loader-ghidra.txt` 定位地图归属查找、类型查找、构造和落地返回。加载时 `FindIndexByName` 对 Player-at-A/B 返回-1，后续跳过对象；实际房屋名字为 `<human player>`、`Computer`、`Neutral`、`Special`。改用实际名字后，六辆 HTNK 和 GAAIRC 均落地成功，机场初始血量2500。不能将此单人测试中的名字推广成所有多人局的通用槽位映射。

`re-airfield-combat-map-load.json` 的初版字符串观察用了固定长度 readCString，零结尾后显示乱码；查找返回-1有效，字符串尾部不可靠。已改成逐字节读到零或长度上限，`runtime-owners` 之后名字清晰。

Area Guard 和 Hunt 没有产生机场受击，尽管对象都存在；没有确认其选敌原因，不可推断它是 RE 根因。`lifecycle` 的12秒测试尚未推进到正模拟帧，也不是成功。`state` 初版 `mission` 实际读取+0xB4（候选排队任务），已纠正为 `current_mission_candidate` +0xAC / `queued_mission_candidate` +0xB4；不能拿旧-1断言无当前任务。

## 原生测试指令与观察分离

界面工具无法连接本地 native pipe，Windows error2；重试/重置仍失败。没有发出界面攻击命令，`re-airfield-combat-ui.json` 不代表玩家点击成功。

`tools/re_fixture_attack.js` 只在显式 `fixture_attack=True` 的单人隔离 harness 使用，默认不加载；测试动作在 `0x55AFB0` 入口、第60帧以后执行一次。调用当前 EXE 虚表+0x3C8的 `0x6FCDB0`，以及+0x1E8的 `0x5B35E0`，按 x86 thiscall 调用；本地头文件提供语义，原始字节/运行中函数入口及实际对象虚表目标均检查。曾候选+0x3C4返回三栈参数，与签名不符，运行前已纠正为+0x3C8。

这些指令绕过玩家输入和网络事件分发，只证明原生攻击/伤害链可观测，不证明多人因果一致性。manifest 明确 `test_intervention`；日志明确 `fixture-intervention`。分析器发现任一标记就拒绝作为正常多人局根因证据，即使有人漏填 capture_scope。

新增 `tools/re_map_load_probe.py` 的归属/落地/删除观察和三个建筑分支观察仅限 local-validation；未自动进入生产采集。地图对象低频状态采样使用本地指针+候选ID+虚表核验，仍不构成完整生命周期身份。

最新 controller 为未来新记录保存完整 `probe.js`、`probe-config.json` 和两者SHA256；两次先前运行尚无这项归档，不回填假装当时已记录。默认多人 profile 仍v10，可选 damage 为v12；以上本地附加探针由配置区分。

## 运行和校验

```powershell
conda run -n waw2 python -m tools.test_re_airfield_combat --clone D:/wenjian/moxing/qt5/waw-re-validation-20261027-gated3 --seconds 25 --fixture-attack --output docs/re-airfield-combat-new.json
conda run -n waw2 python -m tools.validate_re_airfield_fixture <capture目录> --output <新验证JSON>
```

请为每次运行使用新输出名。harness 内部 capture/输入备份用唯一目录。只有实测目标伤害、完整来源/返回、血量下降、无记录问题、无运行错误、配置恢复及自有进程清理，才可接受测试成功。离线验证器不会把0伤害、错攻击者、缺返回当通过。

本轮90项针对性pytest通过（airfield_fixture/flight/damage_evidence/flight_controller/combat_scenario/probe_reuse/rng_evidence/capture_worker），JS语法通过，git diff --check无错误（原有换行警告）。尚未运行整个仓库测试，不能声称全仓通过。

## 下一步

1. 建立真停机关系：飞机类型/归属/位置不足以证明停泊，必须观察机场radio非空项、飞机虚表及进出关系。确认后再攻击。
2. 在关联对象循环增加实际关系比较、距离分支、类型标志出口，以及飞机死亡/RNG/创建对象写入；先验证非空关系，再扩展分支点。
3. 建立相同配置和相同事件的双端攻击，使用真实网络命令路径；人工单端测试指令不可直接用作双端同步实验。再做有/无飞机、不同弹头溅射、致命/非致命对照。
4. 跟踪首次跨端分叉的输入与更早写入，直到受控修复/反转能解释真实 RE。历史ZIP均早于359，只作线索，不能由当前无复现断言旧问题修好了。
5. C++低开销采集、房主收集、启动器生命周期/按钮、多物理机器验证仍未完成；当前是Python+Frida开发原型。
